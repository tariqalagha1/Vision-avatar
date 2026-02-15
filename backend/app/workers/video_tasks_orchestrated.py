"""
Orchestrated Celery task for video synthesis.
Uses scheduler decisions + GPU locking while falling back to legacy executor.
"""

import asyncio
import uuid as uuid_mod

from celery import shared_task
from loguru import logger
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker as async_sessionmaker

from app.core.config import settings
from app.db.models.video import Video
from app.db.models.job_metadata import JobMetadata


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


async def _orchestrated_flow(job_id_str: str, sync_db: Session):
    """
    Orchestrated execution flow:
    1. Load job metadata
    2. (New) Remote-First: Wait for remote worker execution
    3. Run scheduler to pick worker+GPU (Local fallback)
    4. Allocate GPU lock
    5. Execute via legacy executor
    6. Release GPU lock
    7. Update job status
    """
    from app.orchestrator.scheduler import scheduler
    from app.orchestrator.gpu_lock_manager import gpu_lock_manager
    from app.orchestrator.queue_manager import queue_manager
    from app.services.legacy_executor import LegacyExecutor
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker as sa_sessionmaker
    from sqlalchemy import select

    job_id = uuid_mod.UUID(job_id_str)

    # Create an async session for scheduler/lock operations
    async_engine = create_async_engine(settings.DATABASE_URL, pool_pre_ping=True)
    
    # Use expire_on_commit=False to keep objects accessible after flush/commit
    AsyncSessionLocal = sa_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)

    allocation_created = False
    selected_worker_id = None
    selected_gpu_id = None

    try:
        # Load initial metadata
        async with AsyncSessionLocal() as async_db:
            stmt = select(JobMetadata).where(JobMetadata.id == job_id)
            result = await async_db.execute(stmt)
            job_meta = result.scalar_one_or_none()

            if not job_meta:
                logger.error(f"Orchestrated: JobMetadata {job_id} not found — falling back to legacy")
                return None  # Signal fallback

            video_id = job_meta.video_id
            logger.info(f"Orchestrated: Processing job={job_id} video={video_id}")

            # ─── REMOTE FIRST EXECUTION ──────────────────────────────────────
            if settings.FF_REMOTE_FIRST:
                logger.info(f"Orchestrated: Remote-First enabled. Waiting for worker claim (timeout={settings.REMOTE_CLAIM_TIMEOUT_SECONDS}s)...")
                
                # Make available for workers
                job_meta.status = "queued"
                await async_db.commit()

                # Poll for remote completion
                start_time = asyncio.get_event_loop().time()
                while (asyncio.get_event_loop().time() - start_time) < settings.REMOTE_CLAIM_TIMEOUT_SECONDS:
                    await async_db.refresh(job_meta)
                    
                    if job_meta.status == "completed":
                        logger.info(f"Orchestrated: Job {job_id} completed remotely by {job_meta.assigned_worker_id}")
                        
                        # Sync result to Video record
                        video_obj = await async_db.get(Video, video_id)
                        if video_obj:
                            video_obj.status = "success"
                            video_obj.file_path = job_meta.result_url
                            video_obj.progress = 100
                            video_obj.message = "Synthesis complete (Remote)"
                            await async_db.commit()

                        return {"status": "completed", "video_id": video_id, "worker": job_meta.assigned_worker_id}
                    
                    if job_meta.status == "failed":
                        logger.error(f"Orchestrated: Job {job_id} failed remotely: {job_meta.error_message}")
                        raise Exception(f"Remote worker failed: {job_meta.error_message}")

                    # If claimed by a remote worker, extend timeout logic or just wait
                    # For now, we stick to strict timeout to avoid hang if worker accepts but hangs
                    
                    await asyncio.sleep(settings.REMOTE_POLL_INTERVAL_SECONDS)
                
                logger.warning(f"Orchestrated: Remote execution timed out. Falling back to local execution.")
                
                # Reset status to running so local scheduler can take over
                # (though scheduler might need it to be queued? let's check scheduler logic)
                # Actually, our scheduler simulation checks capabilities, it doesn't care about status much 
                # but we should ensure we own it now.
                job_meta.status = "running" 
                # Clear any partial remote assignment
                job_meta.assigned_worker_id = None
                job_meta.assigned_gpu_id = None 
                await async_db.commit()

            # ─── LOCAL FALLBACK EXECUTION ────────────────────────────────────

            # 2. Run scheduler for local allocation
            try:
                decision = await scheduler.simulate_schedule(
                    db=async_db,
                    job_metadata=job_meta
                )
            except Exception as e:
                logger.warning(f"Orchestrated: Scheduler failed ({e}) — falling back to legacy")
                await queue_manager.update_status(async_db, job_id, "running")
                return {"fallback": True, "video_id": video_id}

            if not decision or decision.get("error"):
                logger.warning(f"Orchestrated: No candidate found — falling back to legacy")
                await queue_manager.update_status(async_db, job_id, "running")
                return {"fallback": True, "video_id": video_id}

            selected = decision["decision"]
            selected_worker_id = selected["worker_id"]
            selected_gpu_id = selected["gpu_id"]

            logger.info(
                f"Orchestrated: Scheduler selected Worker={selected_worker_id} "
                f"GPU={selected_gpu_id} ({selected['gpu_model']}) for job={job_id}"
            )

            # 3. Allocate GPU lock
            try:
                await gpu_lock_manager.allocate_gpu(
                    db=async_db,
                    worker_id=selected_worker_id,
                    gpu_id=selected_gpu_id,
                    job_id=job_id
                )
                allocation_created = True
                logger.info(f"Orchestrated: GPU lock acquired — Worker={selected_worker_id} GPU={selected_gpu_id}")
            except Exception as e:
                logger.warning(f"Orchestrated: GPU lock failed ({e}) — falling back to legacy")
                return {"fallback": True, "video_id": video_id}

            # 4. Update job status to running
            await queue_manager.update_status(async_db, job_id, "running")

        # 5. Execute via legacy executor (uses sync DB)
        # Note: We exited the async session context to do sync execution, 
        # but we maintained the lock via `allocation_created` flag logic deferred to finally block.
        try:
            # Re-query video in sync session
            video = sync_db.query(Video).filter(Video.id == video_id).first()
            if not video:
                logger.error(f"Orchestrated: Video {video_id} not found")
                return {"error": "Video not found"}

            user_id = video.owner_id
            executor = LegacyExecutor()
            result = await executor.execute_synthesis(video.id, user_id, sync_db)

            # 6. Update job status
            async with AsyncSessionLocal() as async_db:
                result_url = result.get("file_path") if isinstance(result, dict) else None
                await queue_manager.update_status(async_db, job_id, "completed", result_url=result_url)

            logger.info(f"Orchestrated: Job {job_id} completed successfully (Local)")
            return result
        except Exception as e:
            async with AsyncSessionLocal() as async_db:
                await queue_manager.update_status(async_db, job_id, "failed", error_message=str(e))
            raise e

    except Exception as e:
        logger.error(f"Orchestrated: Execution failed for job={job_id}: {e}")
        # Ensure failure status is set if not already
        try:
            async with AsyncSessionLocal() as async_db:
                 await queue_manager.update_status(async_db, job_id, "failed")
        except:
            pass
        raise
    
    finally:
        # 7. Always release GPU lock if we created one
        if allocation_created:
            try:
                async with AsyncSessionLocal() as async_db:
                    await gpu_lock_manager.release_gpu(async_db, job_id)
                    logger.info(f"Orchestrated: GPU lock released for job={job_id}")
            except Exception as release_err:
                logger.error(f"Orchestrated: Failed to release GPU lock for job={job_id}: {release_err}")

        await async_engine.dispose()


@shared_task(bind=True, name="app.workers.video_tasks_orchestrated.synthesize_video_orchestrated", max_retries=2)
def synthesize_video_orchestrated(self, job_id: str):
    """
    Orchestrated video synthesis task.
    Uses scheduler + GPU locking with automatic fallback to legacy execution.
    """
    from app.workers.video_tasks import synthesize_video

    db: Session = SyncSessionLocal()
    try:
        result = _run_async(_orchestrated_flow(job_id, db))

        # If orchestrated flow signals fallback, run legacy
        if result is None or (isinstance(result, dict) and result.get("fallback")):
            video_id = result.get("video_id") if isinstance(result, dict) else None
            if video_id:
                logger.info(f"Orchestrated: Executing legacy fallback for video_id={video_id}")
                video = db.query(Video).filter(Video.id == video_id).first()
                if video:
                    executor_module = __import__('app.services.legacy_executor', fromlist=['LegacyExecutor'])
                    executor = executor_module.LegacyExecutor()
                    return _run_async(executor.execute_synthesis(video.id, video.owner_id, db))
            # Ultimate fallback: can't determine video_id
            logger.error(f"Orchestrated: Cannot determine video for fallback, job_id={job_id}")
            return {"error": "Fallback failed — unknown video"}

        return result

    except Exception as e:
        logger.error(f"Orchestrated task error: {e}")
        # Mark video as failed
        try:
            from sqlalchemy import select as sa_select
            job_meta = db.query(JobMetadata).filter(JobMetadata.id == uuid_mod.UUID(job_id)).first()
            if job_meta:
                video = db.query(Video).filter(Video.id == job_meta.video_id).first()
                if video:
                    video.status = "failed"
                    video.message = str(e)
                    db.commit()
        except Exception:
            pass
        raise self.retry(exc=e, countdown=30)
    finally:
        db.close()
