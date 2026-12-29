from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.models.enums import Gender, WorkoutGoal
from app.models.member import Member, MemberWorkoutGoal
from app.schemas.member import MemberCreate, MemberRead, MemberUpdate


def valid_member_payload(**overrides):
    payload = {
        "full_name": "  Rahul Kumar  ",
        "phone": "+91 98765 43210",
        "email": "rahul@example.com",
        "gender": Gender.male,
        "goals": [WorkoutGoal.fitness, WorkoutGoal.weight_loss],
    }
    payload.update(overrides)
    return payload


def test_member_create_normalizes_name_and_phone():
    member = MemberCreate(**valid_member_payload())
    assert member.full_name == "Rahul Kumar"
    assert member.phone == "+919876543210"


def test_member_create_rejects_invalid_indian_mobile():
    with pytest.raises(ValidationError):
        MemberCreate(**valid_member_payload(phone="1234567890"))


def test_member_create_rejects_duplicate_goals():
    with pytest.raises(ValidationError):
        MemberCreate(**valid_member_payload(goals=["fitness", "fitness"]))


def test_member_create_requires_health_consent_for_health_notes():
    with pytest.raises(ValidationError):
        MemberCreate(**valid_member_payload(health_notes="Knee injury"))


def test_member_create_accepts_health_notes_with_consent():
    member = MemberCreate(
        **valid_member_payload(health_notes="Knee injury", health_consent=True)
    )
    assert member.health_consent is True


def test_member_create_rejects_future_date_of_birth():
    with pytest.raises(ValidationError):
        MemberCreate(**valid_member_payload(date_of_birth=date.today() + timedelta(days=1)))


def test_member_update_empty_goals_clears_goals():
    update = MemberUpdate(goals=[])
    assert update.goals == []


def test_member_update_rejects_null_whatsapp_opt_in():
    with pytest.raises(ValidationError):
        MemberUpdate(whatsapp_opt_in=None)


def test_member_read_exposes_normalized_goals():
    now = datetime.now(timezone.utc)
    member = Member(
        id=uuid4(),
        full_name="Rahul Kumar",
        phone="+919876543210",
        whatsapp_opt_in=False,
        created_at=now,
        updated_at=now,
        workout_goals=[MemberWorkoutGoal(goal=WorkoutGoal.fitness)],
    )
    result = MemberRead.model_validate(member)
    assert result.goals == [WorkoutGoal.fitness]
