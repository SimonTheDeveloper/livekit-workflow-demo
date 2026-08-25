from dataclasses import dataclass, field

from livekit import rtc

from agent.main import SIP_CALLER_PHONE_ATTRIBUTE, detect_channel_and_caller
from shared.models import Channel


@dataclass
class _FakeParticipant:
    """Minimal stand-in for rtc.RemoteParticipant — only the attributes
    detect_channel_and_caller actually reads."""

    kind: int
    attributes: dict = field(default_factory=dict)


def test_sip_participant_is_phone_channel_with_caller_number():
    participant = _FakeParticipant(
        kind=rtc.ParticipantKind.PARTICIPANT_KIND_SIP,
        attributes={SIP_CALLER_PHONE_ATTRIBUTE: "+491701234567"},
    )
    channel, caller_phone = detect_channel_and_caller(participant)
    assert channel is Channel.PHONE
    assert caller_phone == "+491701234567"


def test_sip_participant_without_phone_attribute_still_phone_channel():
    participant = _FakeParticipant(kind=rtc.ParticipantKind.PARTICIPANT_KIND_SIP, attributes={})
    channel, caller_phone = detect_channel_and_caller(participant)
    assert channel is Channel.PHONE
    assert caller_phone is None


def test_standard_participant_is_web_channel():
    participant = _FakeParticipant(kind=rtc.ParticipantKind.PARTICIPANT_KIND_STANDARD)
    channel, caller_phone = detect_channel_and_caller(participant)
    assert channel is Channel.WEB
    assert caller_phone is None
