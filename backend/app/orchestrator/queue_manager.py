"""
Queue Manager
Handles job metadata state transitions and retrieval.
"""

from datetime import datetime, timezone, timedelta
from typing import List, Optional
from uuid import UUID
from sqlalchemy import select, update, or_
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.db.models.job_metadata import JobMetadata

class QueueManager:
    """
    Manages the lifecycle of job metadata.
    """

    @staticmethod
    async def get_pending_jobs(db: AsyncSession) -> List[JobMetadata]:
        """Fetch all queued jobs sorted by priority and age, respecting retry backoff."""
        now = datetime.now(timezone.utc)
        stmt = (
            select(JobMetadata)
            .where(
                JobMetadata.status == "queued",
                or_(
                    JobMetadata.next_retry_at == None,
                    JobMetadata.next_retry_at <= now
                )
            )
            .order_by(JobMetadata.priority.desc(), JobMetadata.created_at.asc())
        )
        
        result = await db.execute(stmt)
        return result.scalars().all()

    @staticmethod
    async def increment_retry(db: AsyncSession, job_id: UUID, base_delay: int = 10):
        """
        Increment the retry count and set next_retry_at with exponential backoff.
        Next retry = now + base_delay * 2^retry_count
        """
        # Fetch current retry count
        stmt = select(JobMetadata.retry_count).where(JobMetadata.id == job_id)
        curr_retry = (await db.execute(stmt)).scalar() or 0
        
        next_delay = base_delay * (2 ** curr_retry)
        next_retry_at = datetime.now(timezone.utc) + timedelta(seconds=next_delay)
        
        stmt = update(JobMetadata).where(JobMetadata.id == job_id).values(
            retry_count=curr_retry + 1,
            status="queued",
            next_retry_at=next_retry_at,
            assigned_worker_id=None,
            assigned_gpu_id=None
        )
        await db.execute(stmt)
        await db.commit()
        logger.info(f"Queue Manager: Incremented retry for job {job_id}. Next retry in {next_delay}s at {next_retry_at}")

    @staticmethod
    async def update_status(db: AsyncSession, job_id: UUID, new_status: str, 
                            result_url: Optional[str] = None, 
                            error_message: Optional[str] = None):
        """Update job status with optional result or error."""
        values = {"status": new_status}
        if result_url:
            values["result_url"] = result_url
        if error_message:
            values["error_message"] = error_message

        stmt = update(JobMetadata).where(JobMetadata.id == job_id).values(**values)
        await db.execute(stmt)
        await db.commit()
        logger.info(f"Queue Manager: Job {job_id} status -> {new_status}")

# Global instance for queue management
queue_manager = QueueManager()
