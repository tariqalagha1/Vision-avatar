"""
Celery tasks for video synthesis — async GPU job orchestration.
Replaces the polling loop in Electron: src/main/service/video.js (loopPending, synthesisVideo)
"""

import asyncio
import time
import uuid

from celery import shared_task
from loguru import logger
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.models.video import Video
from app.models.avatar_model import AvatarModel
from app.models.voice import Voice

# Synchronous DB session for Celery workers (Celery doesn't support async natively)
sync_engine = create_engine(settings.DATABASE_URL_SYNC, pool_pre_ping=True)
SyncSessionLocal = sessionmaker(bind=sync_engine)


def _run_async(coro):
    """Helper to run async code in sync Celery tasks."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@shared_task(bind=True, name="app.tasks.video_tasks.synthesize_video", max_retries=2)
def synthesize_video(self, video_id: int, user_id: int):
    """
    Full video synthesis pipeline:
    1. Generate audio via TTS (if no custom audio uploaded)
    2. Submit video synthesis job to Face2Face service
    3. Poll for completion
    4. Update video record with result

    Replaces: synthesisVideo() + loopPending() in src/main/service/video.js
    """
    from app.clients.f2f_client import F2FClient
    from app.clients.tts_client import TTSClient
    from app.core.storage import storage

    f2f = F2FClient(base_url=settings.F2F_SERVICE_URL)
    tts = TTSClient(base_url=settings.TTS_SERVICE_URL)

    db: Session = SyncSessionLocal()

    try:
        # 1. Load video record
        video = db.query(Video).filter(Video.id == video_id, Video.owner_id == user_id).first()
        if not video:
            logger.error(f"Video not found: id={video_id}")
            return {"error": "Video not found"}

        video.status = "pending"
        video.message = "Submitting task..."
        db.commit()

        # 2. Load model
        model = db.query(AvatarModel).filter(AvatarModel.id == video.model_id).first()
        if not model:
            video.status = "failed"
            video.message = "Avatar model not found"
            db.commit()
            return {"error": "Model not found"}

        # 3. Generate audio if needed
        audio_path = video.audio_path
        if not audio_path:
            voice = db.query(Voice).filter(
                Voice.id == (video.voice_id or model.voice_id)
            ).first()

            if not voice:
                video.status = "failed"
                video.message = "Voice profile not found"
                db.commit()
                return {"error": "Voice not found"}

            video.message = "Generating audio..."
            db.commit()

            # Generate audio via TTS
            audio_bytes = _run_async(tts.generate_audio(
                text=video.text_content,
                reference_audio=voice.asr_format_audio_url,
                reference_text=voice.reference_audio_text,
            ))

            # Save audio to storage
            audio_filename = f"{uuid.uuid4().hex}.wav"
            audio_path = _run_async(storage.upload_bytes(
                audio_bytes,
                audio_filename,
                folder=f"users/{user_id}/audio",
            ))
            video.audio_path = audio_path
            db.commit()

        logger.info(f"Audio ready: {audio_path}")

        # 4. Submit video synthesis to Face2Face service
        video.message = "Submitting video synthesis..."
        db.commit()

        synthesis_code = str(uuid.uuid4())
        
        # Convert storage paths to absolute paths for GPU service access
        # GPU service needs actual file paths, not relative storage paths
        audio_abs_path = storage.get_absolute_path(audio_path) if hasattr(storage, 'get_absolute_path') else audio_path
        video_abs_path = storage.get_absolute_path(model.video_path) if hasattr(storage, 'get_absolute_path') else model.video_path
        
        logger.info(f"Submitting to F2F: audio={audio_abs_path}, video={video_abs_path}, code={synthesis_code}")
        
        result = _run_async(f2f.submit_video(
            audio_url=audio_abs_path,
            video_url=video_abs_path,
            code=synthesis_code,
        ))

        logger.info(f"F2F submit result: {result}")

        if result.get("code") != 10000:
            video.status = "failed"
            video.message = result.get("msg", "Synthesis submission failed")
            video.code = synthesis_code
            db.commit()
            return {"error": video.message}

        video.code = synthesis_code
        video.status = "pending"
        video.message = "Video synthesis in progress..."
        db.commit()

        # 5. Poll for completion (replaces loopPending)
        max_polls = 600  # 20 minutes max (2s intervals)
        for i in range(max_polls):
            time.sleep(2)

            status_res = _run_async(f2f.query_status(synthesis_code))
            logger.debug(f"Poll {i}: {status_res}")

            if status_res.get("code") in (9999, 10002, 10003):
                video.status = "failed"
                video.message = status_res.get("msg", "Synthesis failed")
                db.commit()
                return {"error": video.message}

            if status_res.get("code") == 10000:
                data = status_res.get("data", {})

                if data.get("status") == 1:
                    # Still processing
                    video.message = data.get("msg", "Processing...")
                    video.progress = data.get("progress", 0)
                    db.commit()

                elif data.get("status") == 2:
                    # Success!
                    video.status = "success"
                    video.message = data.get("msg", "Synthesis complete")
                    video.progress = 100
                    video.file_path = data.get("result")
                    # TODO: Get video duration via ffprobe
                    db.commit()
                    logger.info(f"Video synthesis complete: video_id={video_id}")
                    return {"status": "success", "file_path": video.file_path}

                elif data.get("status") == 3:
                    video.status = "failed"
                    video.message = data.get("msg", "Synthesis failed")
                    db.commit()
                    return {"error": video.message}

        # Timeout
        video.status = "failed"
        video.message = "Synthesis timed out after 20 minutes"
        db.commit()
        return {"error": "Timeout"}

    except Exception as e:
        logger.error(f"Video synthesis error: {e}")
        try:
            video = db.query(Video).filter(Video.id == video_id).first()
            if video:
                video.status = "failed"
                video.message = str(e)
                db.commit()
        except Exception:
            pass
        raise self.retry(exc=e, countdown=30)

    finally:
        db.close()
