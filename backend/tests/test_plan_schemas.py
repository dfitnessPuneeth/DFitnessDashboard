import pytest
from pydantic import ValidationError

from app.models.enums import DurationUnit
from app.schemas.plan import PlanCreate, PlanUpdate


def valid_plan_payload(**overrides):
    payload = {
        "name": "  Monthly Fitness  ",
        "description": "  Flexible monthly gym access.  ",
        "duration_value": 1,
        "duration_unit": "month",
        "price_paise": 150000,
        "is_active": True,
    }
    payload.update(overrides)
    return payload


def test_plan_create_normalizes_name_and_description():
    plan = PlanCreate(**valid_plan_payload())
    assert plan.name == "Monthly Fitness"
    assert plan.description == "Flexible monthly gym access."
    assert plan.duration_unit is DurationUnit.month


def test_plan_create_normalizes_blank_description_to_null():
    plan = PlanCreate(**valid_plan_payload(description="   "))
    assert plan.description is None


@pytest.mark.parametrize("field,value", [
    ("name", "  "),
    ("duration_value", 0),
    ("price_paise", 0),
    ("price_paise", 9_223_372_036_854_775_808),
    ("duration_unit", "week"),
])
def test_plan_create_rejects_invalid_values(field, value):
    with pytest.raises(ValidationError):
        PlanCreate(**valid_plan_payload(**{field: value}))


def test_plan_update_can_clear_description():
    update = PlanUpdate(description=None)
    assert update.model_dump(exclude_unset=True) == {"description": None}


def test_plan_update_can_deactivate_plan():
    update = PlanUpdate(is_active=False)
    assert update.model_dump(exclude_unset=True) == {"is_active": False}


def test_plan_update_rejects_null_name_and_price():
    with pytest.raises(ValidationError):
        PlanUpdate(name=None)
    with pytest.raises(ValidationError):
        PlanUpdate(price_paise=None)
