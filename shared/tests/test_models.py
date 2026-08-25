from shared.models import CallRecord, Channel, Urgency


def _record(**overrides) -> CallRecord:
    defaults = dict(call_id="call-1", channel=Channel.WEB)
    defaults.update(overrides)
    return CallRecord(**defaults)


def test_missing_fields_all_missing_on_fresh_record():
    record = _record()
    assert record.missing_fields() == [
        "caller_name",
        "property_unit",
        "issue_description",
        "urgency",
    ]
    assert not record.is_complete()


def test_missing_fields_shrinks_as_fields_fill_in():
    record = _record(caller_name="Frank Janetschek", urgency=Urgency.MEDIUM)
    assert record.missing_fields() == ["property_unit", "issue_description"]
    assert not record.is_complete()


def test_is_complete_true_once_all_required_fields_set():
    record = _record(
        caller_name="Frank Janetschek",
        property_unit="Einheit 4B",
        issue_description="Heizung defekt",
        urgency=Urgency.URGENT,
    )
    assert record.is_complete()
    assert record.missing_fields() == []


def test_caller_phone_not_required_for_completeness():
    # Web callers or withheld caller ID shouldn't block completion.
    record = _record(
        caller_name="Frank Janetschek",
        property_unit="Einheit 4B",
        issue_description="Heizung defekt",
        urgency=Urgency.LOW,
        caller_phone=None,
    )
    assert record.is_complete()


def test_follow_up_budget_capped_by_max_follow_ups():
    record = _record()  # 4 fields missing
    assert record.follow_up_budget_remaining(follow_ups_asked=0, max_follow_ups=3) == 3
    assert record.follow_up_budget_remaining(follow_ups_asked=2, max_follow_ups=3) == 1
    assert record.follow_up_budget_remaining(follow_ups_asked=3, max_follow_ups=3) == 0


def test_follow_up_budget_capped_by_remaining_missing_fields():
    record = _record(caller_name="Frank", property_unit="4B", issue_description="Leak")
    # Only 1 field missing (urgency), even though 3 follow-ups are still allowed.
    assert record.follow_up_budget_remaining(follow_ups_asked=0, max_follow_ups=3) == 1


def test_follow_up_budget_never_negative():
    record = _record(
        caller_name="Frank",
        property_unit="4B",
        issue_description="Leak",
        urgency=Urgency.LOW,
    )
    assert record.follow_up_budget_remaining(follow_ups_asked=5, max_follow_ups=3) == 0
