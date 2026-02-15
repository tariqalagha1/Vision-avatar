"""
Voice clone endpoints — list voices, audition.
Migrated from Electron IPC: voice/audition
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models.user import User
from app.db.models.voice import Voice
from app.api.schemas.voice import VoiceResponse, VoiceAudition
from app.api.deps import get_current_user
from app.voice.tts_client import tts_client
from app.core.config import settings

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


@router.get("/elevenlabs")
async def elevenlabs_voices(
    current_user: User = Depends(get_current_user),
):
    """
    Get list of available ElevenLabs voices.
    """
    if not settings.ELEVENLABS_API_KEY:
        return {"voices": []}
        
    from app.voice.providers.elevenlabs import ElevenLabsProvider
    provider = ElevenLabsProvider(api_key=settings.ELEVENLABS_API_KEY)
    
    try:
        voices = await provider.get_voices()
        # Map to the format expected by frontend
        formatted_voices = [
            {"id": v["voice_id"], "name": v["name"], "preview_url": v.get("preview_url")} 
            for v in voices
        ]
        return {"voices": formatted_voices}
    except Exception:
        # Fallback to defaults
        DEFAULT_VOICES = [
            {"id": "21m00Tcm4TbcDqoe8KNV", "name": "Rachel (English Female)", "preview_url": "https://storage.googleapis.com/eleven-public-prod/previews/voices/21m00Tcm4TbcDqoe8KNV/Rachel.mp3"},
            {"id": "TxGEqnHWu6378Vn6on3X", "name": "Josh (English Male)", "preview_url": "https://storage.googleapis.com/eleven-public-prod/previews/voices/TxGEqnHWu6378Vn6on3X/Josh.mp3"},
            {"id": "pNInz6obpg8nEByWvOm3", "name": "George (English Male)", "preview_url": "https://storage.googleapis.com/eleven-public-prod/previews/voices/pNInz6obpg8nEByWvOm3/George.mp3"},
            {"id": "VwC51uc4PUblWEJSPzeo", "name": "Abrar (Arabic Female)", "preview_url": "https://storage.googleapis.com/eleven-public-prod/previews/voices/VwC51uc4PUblWEJSPzeo/Abrar.mp3"},
            {"id": "5Spsi3mCH9e7futpnGE5", "name": "Fares (Arabic Male)", "preview_url": "https://storage.googleapis.com/eleven-public-prod/previews/voices/5Spsi3mCH9e7futpnGE5/Fares.mp3"}
        ]
        return {"voices": DEFAULT_VOICES}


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
    voice = None
    if body.voice_id:
        result = await db.execute(
            select(Voice).where(Voice.id == body.voice_id, Voice.owner_id == current_user.id)
        )
        voice = result.scalar_one_or_none()
        if not voice:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Voice not found")

    # Generate audio
    try:
        if settings.ELEVENLABS_API_KEY:
            logger.info("Using ElevenLabs for voice audition")
            from app.voice.providers.elevenlabs import ElevenLabsProvider
            provider = ElevenLabsProvider(api_key=settings.ELEVENLABS_API_KEY)
            
            # Use external_voice_id if provided, otherwise map from voice record
            if body.external_voice_id:
                el_voice_id = body.external_voice_id
            elif voice:
                el_voice_id = voice.asr_format_audio_url if voice.asr_format_audio_url and not voice.asr_format_audio_url.startswith('users/') else "pNInz6obpg8nEByWvOm3"
            else:
                el_voice_id = "pNInz6obpg8nEByWvOm3" # default fallback
                
            audio_data = await provider.generate_audio(
                text=body.text,
                voice_id=el_voice_id
            )
        else:
            if not voice:
                raise HTTPException(status_code=400, detail="voice_id required when ElevenLabs is not configured")
            
            # Generate audio via internal TTS service
            audio_data = await tts_client.generate_audio(
                text=body.text,
                reference_audio=voice.asr_format_audio_url,
                reference_text=voice.reference_audio_text,
            )
    except Exception as e:
        if settings.MOCK_GPU_SERVICES and not settings.ELEVENLABS_API_KEY:
            # Return a tiny silent WAV or just dummy bytes for mock mode
            audio_data = (
                b'RIFF\x2c\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00'
                b'\x40\x1f\x00\x00\x80\x3e\x00\x00\x02\x00\x10\x00data\x08\x00\x00\x00'
                b'\x00\x00\x00\x00\x00\x00\x00\x00'
            )
        else:
            logger.error(f"Voice audition failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    return StreamingResponse(
        iter([audio_data]),
        media_type="audio/mpeg" if settings.ELEVENLABS_API_KEY else "audio/wav",
        headers={"Content-Disposition": 'attachment; filename="audition.mp3"' if settings.ELEVENLABS_API_KEY else 'attachment; filename="audition.wav"'},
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
