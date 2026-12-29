from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import DurationUnit


_POSTGRES_BIGINT_MAX = 9_223_372_036_854_775_807


class PlanCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    duration_value: int = Field(gt=0, le=2_147_483_647)
    duration_unit: DurationUnit
    price_paise: int = Field(gt=0, le=_POSTGRES_BIGINT_MAX)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Plan name cannot be empty")
        return cleaned

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value):
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class PlanUpdate(BaseModel):
    """PATCH payload. Omitted fields remain unchanged; description can be cleared."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    duration_value: int | None = Field(default=None, gt=0, le=2_147_483_647)
    duration_unit: DurationUnit | None = None
    price_paise: int | None = Field(default=None, gt=0, le=_POSTGRES_BIGINT_MAX)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Plan name cannot be null")
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Plan name cannot be empty")
        return cleaned

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value):
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("duration_value", "duration_unit", "price_paise", "is_active")
    @classmethod
    def reject_null_for_non_nullable_fields(cls, value):
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class PlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    duration_value: int
    duration_unit: DurationUnit
    price_paise: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PlanListResponse(BaseModel):
    items: list[PlanRead]
    total: int
    page: int
    page_size: int
    pages: int
