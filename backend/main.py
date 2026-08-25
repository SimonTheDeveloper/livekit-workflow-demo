"""FastAPI control-plane API for the demo.

Current milestone (M0/M1) responsibilities:
  * mint LiveKit access tokens for the web frontend's "Start Demo Call" button
  * keep an in-memory list of calls, as a temporary stand-in "CRM view" until
    the real HubSpot integration lands (M2 — see backend/store.py)
  * receive the finalized call summary from the agent when a call ends

Deliberately NOT yet included (see README.md's milestone table):
  * CAPTCHA verification in front of /api/token (M3)
  * HubSpot push, escalation email (M2/M5)
  * photo upload endpoints (M4)
  * caller-ID allowlist / rate limiting (M3) — those live in the agent, since
    they gate whether a phone call ever reaches the LLM, not the web API
"""
from __future__ import annotations

import logging
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from livekit import api

from backend.schemas import CallRecordOut, FinalizeCallRequest, TokenRequest, TokenResponse
from backend.store import call_store
from shared.config import get_settings
from shared.models import CallRecord, Channel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("backend.main")

app = FastAPI(title="Voice AI intake demo — backend")

app.add_middleware(
    CORSMiddleware,
    # Wide open for the demo; tighten to the actual frontend origin before
    # this is anything other than a controlled pitch demo.
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/token", response_model=TokenResponse)
def create_token(_request: TokenRequest) -> TokenResponse:
    settings = get_settings()
    if settings.livekit_api_key == "devkey":  # noqa: S105 - not a real secret, just the local default
        logger.warning(
            "Using the default local LIVEKIT_API_KEY/SECRET — fine for a local "
            "self-hosted LiveKit dev server, not for anything reachable from "
            "the internet. Set real ones in .env before deploying."
        )

    call_id = f"web-{uuid.uuid4().hex[:12]}"
    record = CallRecord(call_id=call_id, channel=Channel.WEB)
    call_store.create(record)

    token = (
        api.AccessToken(settings.livekit_api_key, settings.livekit_api_secret)
        .with_identity(call_id)
        .with_name("Web caller")
        .with_grants(api.VideoGrants(room_join=True, room=call_id, can_publish=True, can_subscribe=True))
        .to_jwt()
    )

    return TokenResponse(token=token, livekit_url=settings.livekit_url, room_name=call_id, call_id=call_id)


@app.get("/api/calls", response_model=list[CallRecordOut])
def list_calls() -> list[CallRecordOut]:
    return [CallRecordOut.from_record(r) for r in call_store.list()]


@app.get("/api/calls/{call_id}", response_model=CallRecordOut)
def get_call(call_id: str) -> CallRecordOut:
    record = call_store.get(call_id)
    if record is None:
        raise HTTPException(status_code=404, detail="call not found")
    return CallRecordOut.from_record(record)


@app.post("/api/calls/{call_id}/finalize", response_model=CallRecordOut)
def finalize_call(call_id: str, payload: FinalizeCallRequest) -> CallRecordOut:
    """Called by the agent once a call ends. For phone calls this is also the
    first time the backend hears about the call at all (the agent, not this
    API, creates the room for SIP calls), so we upsert rather than requiring
    the record to already exist."""
    record = call_store.get(call_id) or CallRecord(call_id=call_id, channel=payload.channel)

    record.channel = payload.channel
    record.language = payload.language
    record.caller_name = payload.caller_name
    record.caller_phone = payload.caller_phone or record.caller_phone
    record.property_unit = payload.property_unit
    record.issue_description = payload.issue_description
    record.urgency = payload.urgency
    record.transcript_summary = payload.transcript_summary
    record.escalated = payload.escalated
    record.incomplete = not record.is_complete()

    call_store.upsert(record)
    logger.info("call %s finalized (incomplete=%s, escalated=%s)", call_id, record.incomplete, record.escalated)

    # TODO(M2): push `record` to HubSpot here and store the resulting
    # hubspot_contact_url. TODO(M5): if record.escalated, send the
    # escalation email here.

    return CallRecordOut.from_record(record)
