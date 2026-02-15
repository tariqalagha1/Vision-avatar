"""
Pydantic schemas for video synthesis operations.
"""

from datetime import datetime
from pydantic import BaseModel


class VideoCreate(BaseModel):
    name: str | None = None
    model_id: int
    text_content: str | None = None
    voice_id: int | None = None
    external_voice_id: str | None = None


class VideoUpdate(BaseModel):
    name: str | None = None
    model_id: int | None = None
    text_content: str | None = None
    voice_id: int | None = None
    external_voice_id: str | None = None


class VideoMake(BaseModel):
    """Request to start video synthesis."""
    pass


class VideoResponse(BaseModel):
    id: int
    name: str | None = None
    file_path: str | None = None
    file_url: str | None = None
    status: str
    message: str | None = None
    model_id: int | None = None
    voice_id: int | None = None
    external_voice_id: str | None = None
    audio_path: str | None = None
    text_content: str | None = None
    progress: int = 0
    duration: float | None = None
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


class VideoPage(BaseModel):
    total: int
    list: list[VideoResponse]


class VideoProgress(BaseModel):
    """WebSocket message for video synthesis progress."""
    video_id: int
    status: str
    progress: int = 0
    message: str | None = None
    file_url: str | None = None
