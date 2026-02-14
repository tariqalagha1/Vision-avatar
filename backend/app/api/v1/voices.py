"""
Voice clone endpoints — list voices, audition.
Migrated from Electron IPC: voice/audition
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models.user import User
from app.models.voice import Voice
from app.schemas.voice import VoiceResponse, VoiceAudition
from app.api.deps import get_current_user
from app.clients.tts_client import tts_client

router = APIRouter()


@router.get("/", response_model=list[VoiceResponse])
async def list_voices(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all voice profiles for the current user."""
    result = await db.execute(
        select(Voice).where(Voice.owner_id == current_user.id).order_by(Voice.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{voice_id}", response_model=VoiceResponse)
async def get_voice(
    voice_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific voice profile."""
    result = await db.execute(
        select(Voice).where(Voice.id == voice_id, Voice.owner_id == current_user.id)
    )
    voice = result.scalar_one_or_none()
    if not voice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Voice not found")
    return voice


@router.post("/audition")
async def audition_voice(
    body: VoiceAudition,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Preview/audition a voice by generating audio from text.
    Replaces Electron IPC: voice/audition
    """
    result = await db.execute(
        select(Voice).where(Voice.id == body.voice_id, Voice.owner_id == current_user.id)
    )
    voice = result.scalar_one_or_none()
    if not voice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Voice not found")

    # Generate audio via TTS service
    audio_data = await tts_client.generate_audio(
        text=body.text,
        reference_audio=voice.asr_format_audio_url,
        reference_text=voice.reference_audio_text,
    )

    return StreamingResponse(
        iter([audio_data]),
        media_type="audio/wav",
        headers={"Content-Disposition": 'attachment; filename="audition.wav"'},
    )


@router.delete("/{voice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_voice(
    voice_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a voice profile."""
    result = await db.execute(
        select(Voice).where(Voice.id == voice_id, Voice.owner_id == current_user.id)
    )
    voice = result.scalar_one_or_none()
    if not voice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Voice not found")

    await db.delete(voice)
    await db.commit()
