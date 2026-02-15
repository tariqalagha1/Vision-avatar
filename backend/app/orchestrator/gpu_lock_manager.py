"""
GPU Lock Manager
Manages GPU resource allocation and release for job scheduling.
"""

import uuid
from datetime import datetime, timezone
from typing import List, Optional, Set, Tuple
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.db.models.gpu_allocation import GpuAllocation


class GpuLockManager:
    """
    Handles GPU allocation lifecycle.
    Currently passive — used by the shadow scheduler for simulation.
    """

    @staticmethod
    async def allocate_gpu(
        db: AsyncSession,
        worker_id: str,
        gpu_id: int,
        job_id: uuid.UUID,
    ) -> GpuAllocation:
        """
        Create a GPU allocation record after verifying no active lock exists.
        Expects caller to commit.
        """
        # Race-safe check for existing allocation
        stmt = select(GpuAllocation).where(
            GpuAllocation.worker_id == worker_id,
            GpuAllocation.gpu_id == gpu_id,
            GpuAllocation.status == "allocated"
        ).with_for_update()
        
        result = await db.execute(stmt)
        if result.scalar_one_or_none():
            raise Exception(f"GPU {gpu_id} on worker {worker_id} is already allocated")

        allocation = GpuAllocation(
            worker_id=worker_id,
            gpu_id=gpu_id,
            job_id=job_id,
            status="allocated",
        )
        db.add(allocation)
        # No commit here - caller handles transaction
        logger.info(f"GPU Lock: Allocation prepared for worker={worker_id} GPU={gpu_id} job={job_id}")
        return allocation

    @staticmethod
    async def release_gpu(db: AsyncSession, job_id: uuid.UUID):
        """Release all GPU allocations for a given job."""
        stmt = (
            update(GpuAllocation)
            .where(GpuAllocation.job_id == job_id, GpuAllocation.status == "allocated")
            .values(status="released", released_at=datetime.now(timezone.utc))
        )
        await db.execute(stmt)
        await db.commit()
        logger.info(f"GPU Lock: Released allocations for job={job_id}")

    @staticmethod
    async def get_active_allocations(db: AsyncSession) -> List[GpuAllocation]:
        """List all currently active GPU allocations."""
        stmt = select(GpuAllocation).where(GpuAllocation.status == "allocated")
        result = await db.execute(stmt)
        return result.scalars().all()

    @staticmethod
    async def get_locked_gpus(db: AsyncSession) -> Set[Tuple[str, int]]:
        """
        Return a set of (worker_id, gpu_id) tuples that are currently locked.
        Used by the shadow scheduler to exclude busy GPUs.
        """
        stmt = select(
            GpuAllocation.worker_id, GpuAllocation.gpu_id
        ).where(GpuAllocation.status == "allocated")
        result = await db.execute(stmt)
        locked = {(row.worker_id, row.gpu_id) for row in result.all()}
        logger.debug(f"GPU Lock: {len(locked)} GPU(s) currently locked")
        return locked

    @staticmethod
    async def count_active_allocations(db: AsyncSession, worker_id: str) -> int:
        """Count active GPU allocations for a specific worker."""
        stmt = select(func.count(GpuAllocation.id)).where(
            GpuAllocation.worker_id == worker_id,
            GpuAllocation.status == "allocated"
        )
        result = await db.execute(stmt)
        return result.scalar() or 0


# Global instance
gpu_lock_manager = GpuLockManager()
