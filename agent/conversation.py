"""The grievance-intake conversation: system prompt, structured-field capture via
function tools, and the follow-up-question budget described in spec.md.

Split from `main.py` so the conversation design (what the agent is instructed to
do, and how it records what it learns) can be unit tested without a real LiveKit
room, real audio, or real provider credentials.
"""
from __future__ import annotations

import logging
from typing import Optional

from livekit.agents import Agent, RunContext, function_tool

from shared.models import CallRecord, Urgency

logger = logging.getLogger("agent.conversation")

MAX_FOLLOW_UP_QUESTIONS = 3

INSTRUCTIONS = """\
You are the phone/web intake assistant for a property management company \
(Hausverwaltung). A tenant or caller is reporting a problem (a "grievance") \
with their property. Your job in this call:

1. Greet the caller briefly and ask them to describe the issue.
2. Listen, then use the `record_field` tool every time you learn one of: the \
   caller's name, their property/unit, a description of the issue, or how \
   urgent it is (low, medium, or urgent).
3. If, after they've described the issue, some of those fields are still \
   missing, ask short follow-up questions to fill them in — but never ask \
   about a field you already have, and never ask more than {max_follow_ups} \
   follow-up questions in total, even if fields remain unknown. If something \
   is still missing after that budget, politely note that a human will \
   follow up on the rest and move on.
4. If the situation sounds like it could cause ongoing damage or danger (e.g. \
   a burst pipe, gas smell, no heat in freezing weather, a security issue), \
   call `mark_urgent` with a short reason. When in doubt, prefer marking it \
   urgent over not — a human reviews every urgent flag.
5. Before ending the call, briefly confirm back what you captured, in one or \
   two sentences, so the caller can correct anything wrong.

Speak whichever of German or English the caller uses; if they switch \
mid-call, switch with them. Keep responses short and conversational — this is \
a phone call, not a chat window. Do not invent details the caller didn't \
give you.
""".format(max_follow_ups=MAX_FOLLOW_UP_QUESTIONS)


def record_field_on(record: CallRecord, field: str, value: str) -> str:
    """Pure logic behind the `record_field` tool, factored out so it's testable
    without going through LiveKit's FunctionTool wrapping (which isn't directly
    callable from plain Python — see agent/tests/test_conversation.py)."""
    if field == "urgency":
        try:
            record.urgency = Urgency(value.strip().lower())
        except ValueError:
            logger.warning("agent tried to record unrecognized urgency=%r", value)
            return f"'{value}' is not a valid urgency (use low, medium, or urgent)."
    elif field in record.REQUIRED_FIELDS:
        setattr(record, field, value.strip())
    else:
        logger.warning("agent tried to record unknown field=%r", field)
        return f"Unknown field '{field}'; not recorded."

    logger.info("call %s: recorded %s", record.call_id, field)
    return f"Recorded {field}."


def mark_urgent_on(record: CallRecord, reason: str) -> str:
    """Pure logic behind the `mark_urgent` tool; see record_field_on."""
    record.urgency = Urgency.URGENT
    record.escalated = True
    logger.info("call %s: marked urgent (%s)", record.call_id, reason)
    return "Marked urgent. A human will be notified after this call."


class GrievanceIntakeAgent(Agent):
    """LiveKit `Agent` for the grievance-intake flow.

    The conversation logic itself (what counts as "done", how many follow-ups
    are left) lives on `CallRecord` (see shared/models.py) so it stays testable
    independent of this class; this class is mostly the LLM-facing surface
    (instructions + tools) plus a thin wrapper for wiring STT/VAD/LLM/TTS at
    construction time.
    """

    def __init__(self, *, call_record: CallRecord, **agent_kwargs):
        super().__init__(instructions=INSTRUCTIONS, **agent_kwargs)
        self.call_record = call_record
        self.follow_ups_asked = 0

    @function_tool
    async def record_field(
        self,
        context: RunContext,
        field: str,
        value: str,
    ) -> str:
        """Record one piece of structured information learned from the caller.

        Args:
            field: one of "caller_name", "property_unit", "issue_description", "urgency".
                For "urgency", value must be one of "low", "medium", "urgent".
            value: the value to record, as plain text.
        """
        return record_field_on(self.call_record, field, value)

    @function_tool
    async def mark_urgent(self, context: RunContext, reason: str) -> str:
        """Flag this call as urgent, triggering a human-in-the-loop escalation
        notification once the call ends.

        Args:
            reason: a short (one sentence) explanation of why this is urgent.
        """
        return mark_urgent_on(self.call_record, reason)

    def remaining_follow_up_budget(self) -> int:
        return self.call_record.follow_up_budget_remaining(
            self.follow_ups_asked, max_follow_ups=MAX_FOLLOW_UP_QUESTIONS
        )


def summarize_for_crm(record: CallRecord, transcript_text: Optional[str] = None) -> str:
    """Build the plain-text note body that gets attached to the CRM record
    (see providers/crm.py, added in the next milestone). Kept here, next to the
    fields it summarizes, so the two stay in sync; CRM-specific formatting
    (HTML, field truncation, etc.) belongs in the CRM client itself.
    """
    lines = [
        f"Channel: {record.channel.value}",
        f"Caller: {record.caller_name or 'unknown'}",
        f"Property/unit: {record.property_unit or 'unknown'}",
        f"Issue: {record.issue_description or 'unknown'}",
        f"Urgency: {record.urgency.value if record.urgency else 'unknown'}",
    ]
    if record.missing_fields():
        lines.append(f"Incomplete — missing: {', '.join(record.missing_fields())}")
    if transcript_text:
        lines.append("")
        lines.append("Transcript summary:")
        lines.append(transcript_text)
    return "\n".join(lines)
