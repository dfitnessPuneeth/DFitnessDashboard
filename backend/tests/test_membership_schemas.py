from datetime import date
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.membership import MembershipCancelRequest, MembershipCreate
from app.services.membership_service import calculate_end_date


def test_membership_create_accepts_valid_payload():
    payload = MembershipCreate(
        member_id=uuid4(),
        plan_id=uuid4(),
        start_date=date(2027, 1, 1),
        overlap_acknowledged=True,
        notes="  New year membership  ",
    )
    assert payload.notes == "New year membership"
    assert payload.overlap_acknowledged is True


def test_membership_create_normalizes_empty_notes():
    payload = MembershipCreate(
        member_id=uuid4(),
        plan_id=uuid4(),
        start_date=date(2027, 1, 1),
        notes="   ",
    )
    assert payload.notes is None


def test_membership_create_rejects_invalid_uuid():
    with pytest.raises(ValidationError):
        MembershipCreate(member_id="not-a-uuid", plan_id=uuid4(), start_date=date(2027, 1, 1))


def test_cancel_request_normalizes_reason():
    assert MembershipCancelRequest(reason="  Member requested  ").reason == "Member requested"
    assert MembershipCancelRequest(reason=" ").reason is None


def test_day_duration_uses_inclusive_end_date():
    assert calculate_end_date(date(2027, 1, 1), 1, "day") == date(2027, 1, 1)
    assert calculate_end_date(date(2027, 1, 1), 7, "day") == date(2027, 1, 7)


def test_month_duration_clamps_end_of_month():
    assert calculate_end_date(date(2027, 1, 31), 1, "month") == date(2027, 2, 27)
    assert calculate_end_date(date(2028, 1, 31), 1, "month") == date(2028, 2, 28)


def test_year_duration_handles_leap_day():
    assert calculate_end_date(date(2028, 2, 29), 1, "year") == date(2029, 2, 27)


def test_months_and_years_are_inclusive():
    assert calculate_end_date(date(2027, 3, 15), 3, "month") == date(2027, 6, 14)
    assert calculate_end_date(date(2027, 3, 15), 1, "year") == date(2028, 3, 14)
