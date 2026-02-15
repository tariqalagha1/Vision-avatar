"""
Pydantic schemas for voice clone operations.
"""

from datetime import datetime
from pydantic import BaseModel


class VoiceResponse(BaseModel):
    id: int
    origin_audio_path: str | None = None
    lang: str = "en"
    asr_format_audio_url: str | None = None
    reference_audio_text: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class VoiceAudition(BaseModel):
    """Request to preview/audition a voice with text."""
    voice_id: int | None = None
    external_voice_id: str | None = None
    text: str
