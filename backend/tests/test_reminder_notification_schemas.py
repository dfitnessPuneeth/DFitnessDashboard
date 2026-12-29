from datetime import date

import pytest
from pydantic import ValidationError

from app.models.enums import ReminderStatus
from app.schemas.notification import NotificationListResponse
from app.schemas.reminder import ReminderRescheduleRequest, ReminderSkipRequest


def test_reminder_reschedule_accepts_iso_date():
    payload = ReminderRescheduleRequest(reminder_date="2027-01-10")
    assert payload.reminder_date == date(2027, 1, 10)


def test_reminder_skip_reason_is_trimmed():
    payload = ReminderSkipRequest(reason="  Member requested no reminders  ")
    assert payload.reason == "Member requested no reminders"


def test_reminder_skip_rejects_blank_reason():
    with pytest.raises(ValidationError):
        ReminderSkipRequest(reason="   ")


def test_reminder_status_enum_has_expected_states():
    assert {item.value for item in ReminderStatus} == {
        "queued", "sent", "delivered", "read", "failed", "skipped"
    }
