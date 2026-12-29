from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import ReminderStatus


class ReminderRescheduleRequest(BaseModel):
    reminder_date: date


class ReminderSkipRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    reason: str = Field(default="Skipped by gym owner", min_length=1, max_length=500)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Provide a reason for skipping this reminder")
        return value.strip()


class ReminderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    membership_id: UUID
    reminder_date: date
    phone: str
    template_name: str | None
    provider: str | None
    provider_message_id: str | None
    status: ReminderStatus
    attempts: int
    last_attempt_at: datetime | None
    sent_at: datetime | None
    delivered_at: datetime | None
    failure_reason: str | None
    skip_reason: str | None
    created_at: datetime
    updated_at: datetime


class ReminderListResponse(BaseModel):
    items: list[ReminderRead]
    total: int
    page: int
    page_size: int
    pages: int


class ReminderSyncResponse(BaseModel):
    created: int
    eligible_memberships: int


class ReminderQueueResponse(BaseModel):
    reminder: ReminderRead
    message: str
