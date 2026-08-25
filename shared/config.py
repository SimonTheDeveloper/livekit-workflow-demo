"""Central configuration for the demo, read from environment variables / .env.

Every setting the full spec eventually needs is declared here up front, even
though only a subset is wired up in the current milestone (see README.md's
"Milestone status" section for which is which). That avoids re-plumbing config
through every service each time a new milestone lands.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # When true, every external provider (STT/TTS/LLM/CRM/email/SMS/vision) uses an
    # in-memory mock instead of a real API call. Lets the whole stack run locally
    # with zero third-party accounts, at the cost of not actually talking or
    # understanding speech. Real credentials below are only required when this
    # is false for the corresponding provider (see each provider's docstring).
    mock_mode: bool = True

    # --- LiveKit (self-hosted) -------------------------------------------------
    livekit_url: str = "ws://localhost:7880"
    livekit_api_key: str = "devkey"
    livekit_api_secret: str = "devsecret_devsecret_devsecret_32ch"

    # --- Speech-to-text: Deepgram (supports German + English + multilingual) ---
    deepgram_api_key: Optional[str] = None
    deepgram_stt_model: str = "nova-3"
    # "multi" lets Deepgram auto-detect / code-switch between the languages below
    # rather than us picking one per call up front.
    deepgram_stt_language: str = "multi"

    # --- Text-to-speech --------------------------------------------------------
    # Deepgram Aura is English-only (confirmed against the live model list while
    # building this — no German Aura voices exist), so German calls fall back to
    # Azure OpenAI TTS. English calls use Deepgram Aura by default.
    deepgram_tts_model: str = "aura-2-asteria-en"
    azure_tts_endpoint: Optional[str] = None
    azure_tts_deployment: str = "gpt-4o-mini-tts"
    azure_tts_api_key: Optional[str] = None
    azure_tts_voice: str = "ash"

    # --- LLM: Azure OpenAI (chat + vision) --------------------------------------
    azure_openai_endpoint: Optional[str] = None
    azure_openai_deployment: str = "gpt-4o-mini"
    azure_openai_api_key: Optional[str] = None
    azure_openai_api_version: str = "2024-10-21"

    # --- CRM: HubSpot free tier --------------------------------------------------
    hubspot_access_token: Optional[str] = None
    # Portal ("hub") ID, used only to build a human-clickable contact URL in
    # responses; the API calls themselves don't need it.
    hubspot_portal_id: Optional[str] = None

    # --- Escalation email (urgent-case human-in-the-loop stub) ------------------
    escalation_smtp_host: Optional[str] = None
    escalation_smtp_port: int = 587
    escalation_smtp_user: Optional[str] = None
    escalation_smtp_password: Optional[str] = None
    escalation_from_email: Optional[str] = None
    escalation_to_email: Optional[str] = None

    # --- SMS (Twilio-compatible REST API), for the phone channel's photo link --
    sms_account_sid: Optional[str] = None
    sms_auth_token: Optional[str] = None
    sms_from_number: Optional[str] = None

    # --- CAPTCHA gate for the web channel (Cloudflare Turnstile) ----------------
    turnstile_site_key: Optional[str] = None
    turnstile_secret_key: Optional[str] = None

    # --- Phone caller-ID allowlist, comma-separated E.164 numbers ---------------
    allowed_caller_numbers: str = ""

    # --- Abuse / cost caps -------------------------------------------------------
    call_duration_cap_seconds: int = 300
    max_photos_per_call: int = 3
    max_photo_size_mb: float = 5.0
    upload_link_ttl_minutes: int = 45
    rate_limit_max_calls: int = 5
    rate_limit_window_minutes: int = 60

    # Public URL of the web frontend, used to build SMS upload links.
    public_base_url: str = "http://localhost:3000"

    # Internal URL the agent uses to reach the backend's control-plane API.
    backend_internal_url: str = "http://localhost:8001"

    def allowed_numbers_list(self) -> list[str]:
        return [n.strip() for n in self.allowed_caller_numbers.split(",") if n.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton. Use `get_settings.cache_clear()` in tests that
    need to reload from a different environment."""
    return Settings()
