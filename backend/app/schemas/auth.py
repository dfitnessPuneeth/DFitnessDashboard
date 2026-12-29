from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class OwnerBootstrapRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=200)


class OwnerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: str
    last_login_at: datetime | None
    created_at: datetime
