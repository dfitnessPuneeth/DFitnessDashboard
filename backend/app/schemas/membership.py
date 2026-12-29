from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import DurationUnit, MembershipStatus


class MembershipCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    member_id: UUID
    plan_id: UUID
    start_date: date
    overlap_acknowledged: bool = False
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("notes", mode="before")
    @classmethod
    def normalize_notes(cls, value):
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class MembershipCancelRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    reason: str | None = Field(default=None, max_length=1000)

    @field_validator("reason", mode="before")
    @classmethod
    def normalize_reason(cls, value):
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class MembershipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    member_id: UUID
    plan_id: UUID
    plan_name: str
    duration_value: int
    duration_unit: DurationUnit
    # The existing DB column is `price`; its value is stored in paise.
    price: int
    start_date: date
    end_date: date | None
    status: MembershipStatus
    overlap_acknowledged: bool
    paid_at: datetime | None
    cancelled_at: datetime | None
    cancellation_reason: str | None
    notes: str | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime


class MembershipListResponse(BaseModel):
    items: list[MembershipRead]
    total: int
    page: int
    page_size: int
    pages: int
