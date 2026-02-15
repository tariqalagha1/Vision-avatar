"""
Celery tasks for voice model training.
Replaces the voice training logic in Electron: src/main/service/model.js (addModel)
"""

import asyncio
import uuid

from celery import shared_task
from loguru import logger
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.db.models.avatar_model import AvatarModel
from app.db.models.voice import Voice

# Synchronous DB session for Celery workers
sync_engine = create_engine(settings.DATABASE_URL_SYNC, pool_pre_ping=True)
SyncSessionLocal = sessionmaker(bind=sync_engine)


def _run_async(coro):
    """Helper to run async code in sync Celery tasks."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@shared_task(bind=True, name="app.workers.voice_tasks.train_voice_model", max_retries=2)
def train_voice_model(self, model_id: int, user_id: int):
    """
    Train a voice clone model from an avatar model's video:
    1. Extract audio from video (via ffmpeg or pre-extracted)
    2. Send audio to TTS service for voice clone training
    3. Create Voice record and link to AvatarModel

    Replaces: addModel() voice training in src/main/service/model.js
    """
    from app.voice.tts_client import TTSClient
    from app.core.storage import storage

    tts = TTSClient(base_url=settings.TTS_SERVICE_URL)

    db: Session = SyncSessionLocal()

    try:
        # 1. Load model
        model = db.query(AvatarModel).filter(
            AvatarModel.id == model_id, AvatarModel.owner_id == user_id
        ).first()

        if not model:
            logger.error(f"AvatarModel not found: id={model_id}")
            return {"error": "Model not found"}

        if not model.video_path:
            logger.error(f"AvatarModel has no video: id={model_id}")
            return {"error": "No video path"}

        logger.info(f"Starting voice training for model: {model_id}")

        # 2. Extract audio from video
        # In the SaaS version, we use ffmpeg-python on the server side
        # The audio extraction happens on the stored video file
        video_abs_path = storage.get_absolute_path(model.video_path) if hasattr(storage, 'get_absolute_path') else storage.get_url(model.video_path)

        audio_filename = f"{uuid.uuid4().hex}.wav"
        audio_storage_path = f"users/{user_id}/training/{audio_filename}"

        try:
            import ffmpeg as ffmpeg_lib
            audio_abs_path = storage.get_absolute_path(audio_storage_path) if hasattr(storage, 'get_absolute_path') else f"/tmp/{audio_filename}"

            # Ensure directory exists
            import os
            os.makedirs(os.path.dirname(audio_abs_path), exist_ok=True)

            # Extract audio using ffmpeg-python
            (
                ffmpeg_lib
                .input(video_abs_path)
                .output(audio_abs_path, acodec='pcm_s16le', ar=16000, ac=1)
                .overwrite_output()
                .run(quiet=True)
            )
            logger.info(f"Audio extracted: {audio_abs_path}")

            # Update model with audio path
            model.audio_path = audio_storage_path

        except Exception as e:
            logger.error(f"Audio extraction failed: {e}")
            # Continue without audio extraction — the TTS service may handle it
            model.audio_path = model.video_path  # fallback

        db.commit()

        # 3. Train voice clone via TTS service
        # The reference_audio path needs to be accessible by the TTS Docker container
        # Use absolute path for TTS service access
        reference_audio_abs = storage.get_absolute_path(model.audio_path) if hasattr(storage, 'get_absolute_path') else model.audio_path
        
        if settings.MOCK_GPU_SERVICES:
            logger.info("MOCK: Bypassing real voice training and simulating success")
            result = {
                "code": 0,
                "asr_format_audio_url": model.video_path,
                "reference_audio_text": "Mock voice text for development",
            }
        else:
            try:
                logger.info(f"Training voice with audio: {reference_audio_abs}")
                
                result = _run_async(tts.train_voice(
                    audio_path=reference_audio_abs,
                    language="zh",  # Default to Chinese, can be made configurable
                ))

                logger.info(f"TTS training result: {result}")

                if result.get("code") != 0:
                    logger.error(f"Voice training failed: {result}")
                    return {"error": "Voice training failed", "detail": result}

            except Exception as e:
                logger.error(f"Voice training failed: {e}")
                return {"error": "Voice training failed", "detail": str(e)}

        # 4. Create Voice record
        voice = Voice(
            origin_audio_path=model.audio_path,
            lang="en",
            asr_format_audio_url=result.get("asr_format_audio_url"),
            reference_audio_text=result.get("reference_audio_text"),
            owner_id=user_id,
        )
        db.add(voice)
        db.flush()

        # 5. Link voice to model
        model.voice_id = voice.id
        db.commit()

        logger.info(f"Voice training complete: voice_id={voice.id}, model_id={model_id}")
        return {"status": "success", "voice_id": voice.id}

    except Exception as e:
        logger.error(f"Voice training error: {e}")
        raise self.retry(exc=e, countdown=30)

    finally:
        db.close()
