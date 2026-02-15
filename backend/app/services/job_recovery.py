"""
Job Recovery Service — Detects and recovers stuck worker jobs.

This service runs as a background task and monitors jobs assigned to remote workers.
If a worker fails to report a heartbeat within WORKER_HEARTBEAT_TIMEOUT_SECONDS:
  1. The job is considered 'stale' or 'crashed'.
  2. The GPU lock is released.
  3. The job is requeued (if retries remain) or failed (if max retries exceeded).
"""

import asyncio
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.core.config import settings
from app.db.models.job_metadata import JobMetadata
from app.db.models.worker import Worker
from app.orchestrator.gpu_lock_manager import gpu_lock_manager
from app.orchestrator.queue_manager import queue_manager


class JobRecoveryService:
    @staticmethod
    async def recover_stale_jobs(db: AsyncSession):
        """
        Scan for stale running jobs and recover them.
        """
        timeout = timedelta(seconds=settings.WORKER_HEARTBEAT_TIMEOUT_SECONDS)
        cutoff_time = datetime.now(timezone.utc) - timeout

        # Find running jobs with stale heartbeats
        stmt = (
            select(JobMetadata)
            .where(JobMetadata.status == "running")
            # Only recover jobs assigned to remote workers (non-null assigned_worker_id)
            # Legacy local jobs (celery) don't use assigned_worker_id in the same way yet
            .where(JobMetadata.assigned_worker_id.isnot(None))
            .where(
                (JobMetadata.heartbeat_at < cutoff_time) | 
                (JobMetadata.heartbeat_at.is_(None) & (JobMetadata.assigned_at < cutoff_time))
            )
        )
        
        result = await db.execute(stmt)
        stale_jobs = result.scalars().all()

        if not stale_jobs:
            return 0

        logger.info(f"Recovery: Found {len(stale_jobs)} stale jobs. Checking...")

        recovered_count = 0
        for job in stale_jobs:
            try:
                await JobRecoveryService._recover_single_job(db, job)
                recovered_count += 1
            except Exception as e:
                logger.error(f"Recovery: Failed to recover job={job.id}: {e}")

        await db.commit()
        return recovered_count

    @staticmethod
    async def _recover_single_job(db: AsyncSession, job: JobMetadata):
        """
        Recover a single stale job: release lock and requeue/fail.
        Hardens system against spot instances / preemption.
        """
        worker_id = job.assigned_worker_id
        logger.warning(
            f"Recovery: Timeout detected for job={job.id} "
            f"(worker={worker_id}, last_heartbeat={job.heartbeat_at})"
        )

        # 0. Track Worker Failure (Spot/Preempt Metric)
        if worker_id:
            w_stmt = (
                update(Worker)
                .where(Worker.id == worker_id)
                .values(
                    status="offline",
                    failure_count=Worker.failure_count + 1,
                    last_failure_reason="heartbeat_timeout",
                    updated_at=datetime.now(timezone.utc)
                )
            )
            await db.execute(w_stmt)
            logger.warning(f"Recovery: Worker {worker_id} marked OFFLINE (preemption suspected)")

        # 1. Always attempt to release the GPU lock first
        try:
            await gpu_lock_manager.release_gpu(db, job.id)
            logger.info(f"Recovery: Cleaned up lock for job={job.id}")
        except Exception as e:
            logger.error(f"Recovery: Error releasing lock for job={job.id}: {e}")

        # 2. Requeue with Exponential Backoff or Fail
        if job.retry_count < settings.MAX_JOB_RETRIES:
            # Shift backoff logic to queue_manager for consistency
            await queue_manager.increment_retry(db, job.id)
            logger.info(f"Recovery: Job {job.id} REQUEUED with backoff (Attempt {job.retry_count})")
        else:
            # Fail
            job.status = "failed"
            job.error_message = f"Failed after {job.retry_count} retries. Reason: Worker {worker_id} timeout."
            logger.error(f"Recovery: Job {job.id} FAILED permanently (Max retries exceeded)")

