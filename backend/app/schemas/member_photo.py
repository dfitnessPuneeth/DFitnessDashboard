from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MemberPhotoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    photo_path: str
    photo_content_type: str
    photo_size_bytes: int
    photo_updated_at: datetime
