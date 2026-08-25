"""Core data model for a single grievance-intake call.

One `CallRecord` is created per phone call or web session and is filled in as
the conversation progresses, then handed to the CRM/escalation providers when
the call ends (see spec.md, "Interface / contract").
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class Urgency(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    URGENT = "urgent"


class Channel(str, Enum):
    PHONE = "phone"
    WEB = "web"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Photo:
    url: str
    description: Optional[str] = None
    uploaded_at: datetime = field(default_factory=_utcnow)


@dataclass
class CallRecord:
    """Structured notes for one call, matching the fields the proposal's own
    acceptance criteria (Abschnitt 8) asks for: Anrufer, Objekt/Einheit,
    Anliegen, Dringlichkeit."""

    call_id: str
    channel: Channel
    started_at: datetime = field(default_factory=_utcnow)
    language: Optional[str] = None  # "de" or "en", set once detected

    caller_name: Optional[str] = None
    caller_phone: Optional[str] = None
    property_unit: Optional[str] = None
    issue_description: Optional[str] = None
    urgency: Optional[Urgency] = None

    transcript_summary: Optional[str] = None
    photos: list[Photo] = field(default_factory=list)

    escalated: bool = False
    incomplete: bool = False
    hubspot_contact_url: Optional[str] = None

    # Fields the conversation must fill in before the call can be considered
    # complete. Deliberately excludes caller_phone, which isn't always
    # available (e.g. web callers, withheld caller ID).
    REQUIRED_FIELDS: tuple[str, ...] = (
        "caller_name",
        "property_unit",
        "issue_description",
        "urgency",
    )

    def missing_fields(self) -> list[str]:
        return [f for f in self.REQUIRED_FIELDS if not getattr(self, f)]

    def is_complete(self) -> bool:
        return not self.missing_fields()

    def follow_up_budget_remaining(self, follow_ups_asked: int, *, max_follow_ups: int = 3) -> int:
        """How many more clarifying questions the agent is allowed to ask.
        Never more than there are missing fields, and never more than the cap."""
        return max(0, min(max_follow_ups - follow_ups_asked, len(self.missing_fields())))
