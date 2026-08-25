"""Pydantic request/response models for the backend's HTTP API."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from shared.models import Channel, Urgency


class TokenRequest(BaseModel):
    # Optional display name the web visitor can give before connecting; the
    # CAPTCHA gate that should sit in front of this endpoint lands in M3.
    display_name: Optional[str] = None


class TokenResponse(BaseModel):
    token: str
    livekit_url: str
    room_name: str
    call_id: str


class PhotoOut(BaseModel):
    url: str
    description: Optional[str] = None
    uploaded_at: datetime


class CallRecordOut(BaseModel):
    call_id: str
    channel: Channel
    started_at: datetime
    language: Optional[str] = None
    caller_name: Optional[str] = None
    caller_phone: Optional[str] = None
    property_unit: Optional[str] = None
    issue_description: Optional[str] = None
    urgency: Optional[Urgency] = None
    transcript_summary: Optional[str] = None
    photos: list[PhotoOut] = []
    escalated: bool = False
    incomplete: bool = False
    hubspot_contact_url: Optional[str] = None
    missing_fields: list[str] = []

    @classmethod
    def from_record(cls, record) -> "CallRecordOut":
        return cls(
            call_id=record.call_id,
            channel=record.channel,
            started_at=record.started_at,
            language=record.language,
            caller_name=record.caller_name,
            caller_phone=record.caller_phone,
            property_unit=record.property_unit,
            issue_description=record.issue_description,
            urgency=record.urgency,
            transcript_summary=record.transcript_summary,
            photos=[PhotoOut(url=p.url, description=p.description, uploaded_at=p.uploaded_at) for p in record.photos],
            escalated=record.escalated,
            incomplete=record.incomplete,
            hubspot_contact_url=record.hubspot_contact_url,
            missing_fields=record.missing_fields(),
        )


class FinalizeCallRequest(BaseModel):
    """What the agent posts to /api/calls/{call_id}/finalize once a call ends."""

    channel: Channel
    language: Optional[str] = None
    caller_name: Optional[str] = None
    caller_phone: Optional[str] = None
    property_unit: Optional[str] = None
    issue_description: Optional[str] = None
    urgency: Optional[Urgency] = None
    transcript_summary: Optional[str] = None
    escalated: bool = False
