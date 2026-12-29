from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.enums import NotificationType


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    type: NotificationType
    title: str
    message: str
    member_id: UUID | None
    membership_id: UUID | None
    payment_id: UUID | None
    reminder_id: UUID | None
    read_at: datetime | None
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationRead]
    total: int
    unread_total: int
    page: int
    page_size: int
    pages: int


class MarkAllReadResponse(BaseModel):
    updated: int
    read_at: datetime
