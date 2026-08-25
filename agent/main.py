"""LiveKit worker entrypoint: joins a room (phone call or web session), runs
the grievance-intake conversation, and logs the resulting call summary.

Needs a running LiveKit server plus real Deepgram and Azure OpenAI
credentials to actually do anything (see agent/providers.py for why there's
no mock path here, and agent/text_harness.py for testing the conversation
design without them).

HubSpot logging and the escalation email (M2/M5) aren't wired in yet — the
call summary is logged, not sent anywhere, until the backend's
`/api/calls/{id}/finalize` endpoint exists to receive it.
"""
from __future__ import annotations

import logging

from livekit import rtc
from livekit.agents import AgentSession, JobContext, WorkerOptions, cli

from agent.conversation import GrievanceIntakeAgent, summarize_for_crm
from agent.providers import build_llm, build_stt, build_tts_for_language, build_vad
from shared.config import get_settings
from shared.models import CallRecord, Channel

logger = logging.getLogger("agent.main")

# Attribute LiveKit's SIP integration sets on the participant for an inbound
# call; see https://docs.livekit.io/sip/ for the current attribute names.
SIP_CALLER_PHONE_ATTRIBUTE = "sip.phoneNumber"


def detect_channel_and_caller(participant: rtc.RemoteParticipant) -> tuple[Channel, str | None]:
    """Phone calls arrive as a SIP participant; anything else is the web
    channel. Caller-ID allowlist enforcement (M3) hangs off this same
    detection, before the LLM is invoked."""
    if participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP:
        return Channel.PHONE, participant.attributes.get(SIP_CALLER_PHONE_ATTRIBUTE)
    return Channel.WEB, None


async def entrypoint(ctx: JobContext) -> None:
    settings = get_settings()
    await ctx.connect()

    participant = await ctx.wait_for_participant()
    channel, caller_phone = detect_channel_and_caller(participant)

    # Greet in German first (the target market is German property
    # management), but Deepgram's STT language is set to "multi" so the
    # caller can answer in either German or English and the transcript
    # follows them; see shared/config.py.
    language = "de"

    record = CallRecord(
        call_id=ctx.room.name,
        channel=channel,
        caller_phone=caller_phone,
        language=language,
    )
    logger.info(
        "call %s started on %s channel (caller=%s)",
        record.call_id,
        channel.value,
        caller_phone or "unknown",
    )

    vad = build_vad(settings)
    session_kwargs = {
        "stt": build_stt(settings),
        "llm": build_llm(settings),
        "tts": build_tts_for_language(settings, language),
    }
    if vad is not None:
        session_kwargs["vad"] = vad

    session = AgentSession(**session_kwargs)
    agent = GrievanceIntakeAgent(call_record=record)

    async def on_shutdown() -> None:
        record.incomplete = not record.is_complete()
        logger.info("call %s ended:\n%s", record.call_id, summarize_for_crm(record))
        # TODO(M2): POST this record to the backend's /api/calls/{id}/finalize
        # so it gets pushed to HubSpot and, if urgent, triggers the
        # escalation email (M5).

    ctx.add_shutdown_callback(on_shutdown)

    await session.start(agent, room=ctx.room)
    await session.generate_reply(
        instructions=(
            "Greet the caller in German in one short, friendly sentence and ask "
            "what happened. If they reply in English, continue in English."
        )
    )


def run() -> None:
    settings = get_settings()
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            ws_url=settings.livekit_url,
            api_key=settings.livekit_api_key,
            api_secret=settings.livekit_api_secret,
        )
    )


if __name__ == "__main__":
    run()
