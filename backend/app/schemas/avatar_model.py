"""
Pydantic schemas for avatar model CRUD operations.
"""

from datetime import datetime
from pydantic import BaseModel


class AvatarModelCreate(BaseModel):
    name: str


class AvatarModelResponse(BaseModel):
    id: int
    name: str
    video_path: str | None = None
    audio_path: str | None = None
    voice_id: int | None = None
    video_url: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AvatarModelPage(BaseModel):
    total: int
    list: list[AvatarModelResponse]
