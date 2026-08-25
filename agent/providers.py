"""Builds the STT/TTS/LLM instances the conversation uses.

Note on "mock mode": LiveKit's STT/TTS/LLM plugin base classes are streaming
interfaces with a real internal contract (chunked audio streams, incremental
chat deltas, etc.) — faking them convincingly enough to run inside a real
LiveKit room isn't a small shim, and a half-faked one would be worse than none
(it would look like it works and then fail in confusing ways mid-call). So
this module does *not* provide fake STT/TTS/LLM plugins for use inside an
actual voice session; a real session always needs real Deepgram + Azure
OpenAI credentials.

What you get without credentials is `agent/text_harness.py` instead: it runs
the same `GrievanceIntakeAgent` conversation logic (the function tools, the
follow-up budget, CRM summarization) against a scripted fake exchange, with no
network calls at all. That's enough to develop/test the conversation design
itself; see README.md's "Running without credentials" section.
"""
from __future__ import annotations

import logging
from typing import Optional

from livekit.agents import llm as llm_api
from livekit.agents import stt as stt_api
from livekit.agents import tts as tts_api
from livekit.agents import vad as vad_api

from shared.config import Settings

logger = logging.getLogger("agent.providers")


class MissingCredentialsError(RuntimeError):
    """Raised when the worker is asked to start a real voice session but a
    required provider credential is missing from the environment."""


def build_stt(settings: Settings) -> stt_api.STT:
    if not settings.deepgram_api_key:
        raise MissingCredentialsError(
            "DEEPGRAM_API_KEY is not set. A real call needs real speech-to-text; "
            "see README.md for where to get a key, or use agent/text_harness.py "
            "to exercise the conversation logic without one."
        )
    from livekit.plugins import deepgram

    return deepgram.STT(
        model=settings.deepgram_stt_model,
        language=settings.deepgram_stt_language,
        api_key=settings.deepgram_api_key,
    )


def build_vad(settings: Settings) -> Optional[vad_api.VAD]:
    del settings  # reserved for future VAD-related settings

    try:
        from livekit.plugins import silero
    except ImportError:
        logger.warning(
            "Silero VAD plugin is not installed; continuing without VAD. "
            "Install livekit-plugins-silero for production voice runs."
        )
        return None

    return silero.VAD.load()


def build_llm(settings: Settings) -> llm_api.LLM:
    if not (settings.azure_openai_endpoint and settings.azure_openai_api_key):
        raise MissingCredentialsError(
            "AZURE_OPENAI_ENDPOINT / AZURE_OPENAI_API_KEY are not set. See "
            "README.md, or use agent/text_harness.py to exercise the "
            "conversation logic without them."
        )
    from livekit.plugins import openai

    return openai.LLM.with_azure(
        model=settings.azure_openai_deployment,
        azure_endpoint=settings.azure_openai_endpoint,
        azure_deployment=settings.azure_openai_deployment,
        api_key=settings.azure_openai_api_key,
        api_version=settings.azure_openai_api_version,
    )


def build_tts_for_language(settings: Settings, language: str) -> tts_api.TTS:
    """Deepgram Aura has no German voices (verified against the live model
    list while building this: every `aura*` model name ends in `-en`), so
    German calls use Azure OpenAI TTS while English calls use Deepgram Aura.
    If you'd rather run both languages through Azure TTS, delete the `if
    language == "de"` branch below and always take the Azure path."""
    if language == "de":
        if not (settings.azure_tts_endpoint and settings.azure_tts_api_key):
            raise MissingCredentialsError(
                "German call but AZURE_TTS_ENDPOINT / AZURE_TTS_API_KEY are not "
                "set (Deepgram Aura has no German voices, so there's no "
                "fallback for German TTS)."
            )
        from livekit.plugins import openai

        return openai.TTS.with_azure(
            model=settings.azure_tts_deployment,
            voice=settings.azure_tts_voice,
            azure_endpoint=settings.azure_tts_endpoint,
            azure_deployment=settings.azure_tts_deployment,
            api_key=settings.azure_tts_api_key,
        )

    if not settings.deepgram_api_key:
        raise MissingCredentialsError(
            "DEEPGRAM_API_KEY is not set (needed for English TTS via Deepgram Aura)."
        )
    from livekit.plugins import deepgram

    return deepgram.TTS(model=settings.deepgram_tts_model, api_key=settings.deepgram_api_key)
