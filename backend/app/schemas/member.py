import re
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from zoneinfo import ZoneInfo
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models.enums import Gender, WorkoutGoal


_INDIA_MOBILE_RE = re.compile(r"^\+91[6-9][0-9]{9}$")


def _normalize_indian_mobile(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Phone must be provided as a string")
    normalized = re.sub(r"[\s-]", "", value.strip())
    if not _INDIA_MOBILE_RE.fullmatch(normalized):
        raise ValueError("Phone must be an Indian mobile number in +91XXXXXXXXXX format")
    return normalized


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class MemberCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(min_length=1, max_length=160)
    phone: str = Field(min_length=13, max_length=13)
    email: EmailStr | None = None
    date_of_birth: date | None = None
    gender: Gender | None = None
    height_cm: Decimal | None = Field(default=None, ge=50, le=250, max_digits=4, decimal_places=1)
    weight_kg: Decimal | None = Field(default=None, ge=20, le=300, max_digits=4, decimal_places=1)
    goals: list[WorkoutGoal] = Field(default_factory=list, max_length=6)
    address: str | None = Field(default=None, max_length=2000)
    emergency_contact_name: str | None = Field(default=None, max_length=160)
    emergency_contact_phone: str | None = Field(default=None, max_length=32)
    emergency_contact_relation: str | None = Field(default=None, max_length=80)
    health_notes: str | None = Field(default=None, max_length=5000)
    health_consent: bool = False
    whatsapp_opt_in: bool = False

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name cannot be empty")
        return cleaned

    @field_validator("phone", mode="before")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _normalize_indian_mobile(value)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return _normalize_optional_text(value) if isinstance(value, str) else value

    @field_validator(
        "address",
        "emergency_contact_name",
        "emergency_contact_phone",
        "emergency_contact_relation",
        "health_notes",
        mode="before",
    )
    @classmethod
    def normalize_optional_fields(cls, value):
        return _normalize_optional_text(value)

    @field_validator("date_of_birth")
    @classmethod
    def validate_date_of_birth(cls, value: date | None) -> date | None:
        if value is not None and value > datetime.now(ZoneInfo("Asia/Kolkata")).date():
            raise ValueError("Date of birth cannot be in the future")
        return value

    @field_validator("goals")
    @classmethod
    def validate_unique_goals(cls, value: list[WorkoutGoal]) -> list[WorkoutGoal]:
        if len(value) != len(set(value)):
            raise ValueError("Workout goals must not contain duplicates")
        return value

    @model_validator(mode="after")
    def validate_health_consent(self):
        if self.health_notes and not self.health_consent:
            raise ValueError("Explicit health consent is required when health notes are provided")
        return self


class MemberUpdate(BaseModel):
    """PATCH payload. Omitted fields stay unchanged; nullable fields may be cleared."""

    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    phone: str | None = Field(default=None, min_length=13, max_length=13)
    email: EmailStr | None = None
    date_of_birth: date | None = None
    gender: Gender | None = None
    height_cm: Decimal | None = Field(default=None, ge=50, le=250, max_digits=4, decimal_places=1)
    weight_kg: Decimal | None = Field(default=None, ge=20, le=300, max_digits=4, decimal_places=1)
    goals: list[WorkoutGoal] | None = Field(default=None, max_length=6)
    address: str | None = Field(default=None, max_length=2000)
    emergency_contact_name: str | None = Field(default=None, max_length=160)
    emergency_contact_phone: str | None = Field(default=None, max_length=32)
    emergency_contact_relation: str | None = Field(default=None, max_length=80)
    health_notes: str | None = Field(default=None, max_length=5000)
    health_consent: bool | None = None
    whatsapp_opt_in: bool | None = None

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Full name cannot be null")
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name cannot be empty")
        return cleaned

    @field_validator("phone", mode="before")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Phone cannot be null")
        return _normalize_indian_mobile(value)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return _normalize_optional_text(value) if isinstance(value, str) else value

    @field_validator(
        "address",
        "emergency_contact_name",
        "emergency_contact_phone",
        "emergency_contact_relation",
        "health_notes",
        mode="before",
    )
    @classmethod
    def normalize_optional_fields(cls, value):
        return _normalize_optional_text(value)

    @field_validator("date_of_birth")
    @classmethod
    def validate_date_of_birth(cls, value: date | None) -> date | None:
        if value is not None and value > datetime.now(ZoneInfo("Asia/Kolkata")).date():
            raise ValueError("Date of birth cannot be in the future")
        return value

    @field_validator("goals")
    @classmethod
    def validate_unique_goals(cls, value: list[WorkoutGoal] | None) -> list[WorkoutGoal] | None:
        if value is not None and len(value) != len(set(value)):
            raise ValueError("Workout goals must not contain duplicates")
        if value is None:
            raise ValueError("Goals cannot be null; send an empty array to clear all goals")
        return value

    @field_validator("health_consent", "whatsapp_opt_in")
    @classmethod
    def validate_boolean_fields(cls, value: bool | None) -> bool:
        if value is None:
            raise ValueError("This field cannot be null")
        return value

    @model_validator(mode="after")
    def validate_health_consent(self):
        if self.health_consent is False and self.health_notes:
            raise ValueError("Health consent cannot be withdrawn while health notes remain")
        return self


class MemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    phone: str
    email: str | None
    date_of_birth: date | None
    gender: Gender | None
    height_cm: float | None
    weight_kg: float | None
    goals: list[WorkoutGoal]
    address: str | None
    emergency_contact_name: str | None
    emergency_contact_phone: str | None
    emergency_contact_relation: str | None
    photo_path: str | None
    photo_content_type: str | None
    photo_size_bytes: int | None
    photo_updated_at: datetime | None
    health_notes: str | None
    health_consent_at: datetime | None
    whatsapp_opt_in: bool
    whatsapp_opt_in_at: datetime | None
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime


class MemberListResponse(BaseModel):
    items: list[MemberRead]
    total: int
    page: int
    page_size: int
    pages: int
    archive_status: Literal["active", "archived", "all"]
