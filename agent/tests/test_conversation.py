from shared.models import CallRecord, Channel, Urgency
from agent.conversation import (
    GrievanceIntakeAgent,
    mark_urgent_on,
    record_field_on,
    summarize_for_crm,
)


def _record() -> CallRecord:
    return CallRecord(call_id="call-1", channel=Channel.WEB)


def test_record_field_sets_plain_string_fields():
    record = _record()
    result = record_field_on(record, "caller_name", "  Frank Janetschek  ")
    assert record.caller_name == "Frank Janetschek"  # trimmed
    assert "Recorded caller_name" in result


def test_record_field_parses_valid_urgency():
    record = _record()
    record_field_on(record, "urgency", "Urgent")  # case-insensitive
    assert record.urgency == Urgency.URGENT


def test_record_field_rejects_invalid_urgency_without_raising():
    record = _record()
    result = record_field_on(record, "urgency", "extremely bad")
    assert record.urgency is None
    assert "not a valid urgency" in result


def test_record_field_rejects_unknown_field_without_raising():
    record = _record()
    result = record_field_on(record, "favorite_color", "blue")
    assert "Unknown field" in result
    assert record.missing_fields() == list(CallRecord.REQUIRED_FIELDS)


def test_mark_urgent_sets_urgency_and_escalated_flag():
    record = _record()
    result = mark_urgent_on(record, "burst pipe, active flooding")
    assert record.urgency == Urgency.URGENT
    assert record.escalated is True
    assert "human will be notified" in result


def test_grievance_intake_agent_wraps_record_and_starts_with_zero_follow_ups():
    record = _record()
    agent = GrievanceIntakeAgent(call_record=record)
    assert agent.call_record is record
    assert agent.follow_ups_asked == 0
    assert agent.remaining_follow_up_budget() == 3  # 4 fields missing, capped at 3


def test_remaining_follow_up_budget_drops_as_fields_and_asks_accumulate():
    record = _record()
    agent = GrievanceIntakeAgent(call_record=record)
    record_field_on(record, "caller_name", "Frank")
    agent.follow_ups_asked = 1
    # 3 fields still missing, 2 follow-ups still allowed by the cap of 3
    assert agent.remaining_follow_up_budget() == 2


def test_summarize_for_crm_includes_missing_fields_note_when_incomplete():
    record = _record()
    record_field_on(record, "caller_name", "Frank")
    summary = summarize_for_crm(record)
    assert "Caller: Frank" in summary
    assert "Property/unit: unknown" in summary
    assert "Incomplete — missing:" in summary
    assert "property_unit" in summary


def test_summarize_for_crm_omits_missing_note_when_complete():
    record = _record()
    record_field_on(record, "caller_name", "Frank")
    record_field_on(record, "property_unit", "Einheit 4B")
    record_field_on(record, "issue_description", "Heizung defekt")
    record_field_on(record, "urgency", "medium")
    summary = summarize_for_crm(record, transcript_text="Caller reported no heat since this morning.")
    assert "Incomplete" not in summary
    assert "Transcript summary:" in summary
    assert "no heat since this morning" in summary
