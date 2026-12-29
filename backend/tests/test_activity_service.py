from app.services.activity_service import activity_summary, normalize_action, safe_values


def test_action_normalization_groups_business_events() -> None:
    assert normalize_action("created") == "created"
    assert normalize_action("deleted") == "deleted"
    assert normalize_action("cancelled") == "updated"
    assert normalize_action("payment_succeeded") == "updated"
    assert normalize_action("rescheduled") == "updated"


def test_activity_summary_uses_human_readable_event() -> None:
    assert activity_summary("whatsapp_reminder", "rescheduled") == "Rescheduled reminder"
    assert activity_summary("payment", "payment_succeeded") == "Marked payment successful for payment"


def test_safe_values_excludes_contact_and_free_text_fields() -> None:
    values = {
        "status": "active",
        "phone": "+919999999999",
        "email": "private@example.com",
        "notes": "private note",
        "amount_paise": 120000,
    }
    assert safe_values("payment", values) == {"status": "active", "amount_paise": 120000}


def test_safe_values_returns_none_when_no_allowed_fields_exist() -> None:
    assert safe_values("member", {"phone": "123", "address": "private"}) is None
