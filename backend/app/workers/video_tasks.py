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
from app.db.models.video import Video
from app.db.models.avatar_model import AvatarModel
from app.db.models.voice import Voice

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


@shared_task(bind=True, name="app.workers.video_tasks.synthesize_video", max_retries=2)
def synthesize_video(self, video_id: int, user_id: int):
    """
    Thin wrapper around LegacyExecutor to preserve Celery async behavior.
    """
    from app.services.legacy_executor import LegacyExecutor

    db: Session = SyncSessionLocal()
    try:
        executor = LegacyExecutor()
        # Bridge sync Celery task to async service logic
        return _run_async(executor.execute_synthesis(video_id, user_id, db))
    except Exception as e:
        logger.error(f"Video synthesis error: {e}")
        try:
            # Update status on failure before retrying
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
