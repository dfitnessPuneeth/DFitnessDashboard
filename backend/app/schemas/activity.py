from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel

ActivityActionGroup = Literal["created", "updated", "deleted"]
ActivityEntityType = Literal["member", "plan", "membership", "payment", "reminder"]


class ActivityRead(BaseModel):
    id: int
    entity_type: ActivityEntityType
    entity_id: str
    action: ActivityActionGroup
    summary: str
    old_values: dict[str, Any] | None
    new_values: dict[str, Any] | None
    created_at: datetime


class ActivityListResponse(BaseModel):
    items: list[ActivityRead]
    total: int
    page: int
    page_size: int
    pages: int
