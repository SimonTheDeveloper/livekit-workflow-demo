import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.store import call_store


@pytest.fixture(autouse=True)
def _clear_store():
    # The store is a module-level singleton; reset it between tests so they
    # don't leak calls into each other.
    call_store._calls.clear()  # noqa: SLF001 - test-only reach into internals
    yield
    call_store._calls.clear()  # noqa: SLF001


@pytest.fixture
def client():
    return TestClient(app)


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_token_returns_room_and_call_id_and_registers_call(client):
    resp = client.post("/api/token", json={"display_name": "Frank"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["room_name"] == body["call_id"]
    assert body["token"]  # a JWT string
    assert body["livekit_url"]

    listed = client.get("/api/calls").json()
    assert len(listed) == 1
    assert listed[0]["call_id"] == body["call_id"]
    assert listed[0]["channel"] == "web"


def test_get_call_not_found(client):
    resp = client.get("/api/calls/does-not-exist")
    assert resp.status_code == 404


def test_finalize_call_creates_record_when_none_existed(client):
    resp = client.post(
        "/api/calls/phone-abc123/finalize",
        json={
            "channel": "phone",
            "language": "de",
            "caller_name": "Frank Janetschek",
            "caller_phone": "+491701234567",
            "property_unit": "Einheit 4B",
            "issue_description": "Heizung defekt",
            "urgency": "urgent",
            "transcript_summary": "Caller reports no heat since this morning.",
            "escalated": True,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["call_id"] == "phone-abc123"
    assert body["urgency"] == "urgent"
    assert body["escalated"] is True
    assert body["incomplete"] is False
    assert body["missing_fields"] == []


def test_finalize_call_flags_incomplete_when_fields_missing(client):
    resp = client.post(
        "/api/calls/web-xyz/finalize",
        json={"channel": "web", "caller_name": "Frank"},
    )
    body = resp.json()
    assert body["incomplete"] is True
    assert "property_unit" in body["missing_fields"]


def test_finalize_call_updates_existing_record_from_token(client):
    token_resp = client.post("/api/token", json={}).json()
    call_id = token_resp["call_id"]

    finalize_resp = client.post(
        f"/api/calls/{call_id}/finalize",
        json={"channel": "web", "caller_name": "Frank", "urgency": "low"},
    )
    assert finalize_resp.status_code == 200
    listed = client.get("/api/calls").json()
    assert len(listed) == 1  # updated in place, not duplicated
    assert listed[0]["caller_name"] == "Frank"
