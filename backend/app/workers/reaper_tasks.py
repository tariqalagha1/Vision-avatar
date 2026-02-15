"""
Reaper Tasks
Periodically identifies and terminates idle GPU workers.
"""

import asyncio
from datetime import datetime, timezone, timedelta
from celery import shared_task
from sqlalchemy import select
from loguru import logger

from app.db.session import AsyncSessionLocal
from app.db.models.worker import Worker
from app.db.models.gpu_allocation import GpuAllocation
from app.core.config import settings
from app.orchestrator.termination_provider import termination_provider

def _run_async(coro):
    """Helper to run async code in sync Celery tasks."""
    return asyncio.run(coro)

@shared_task(name="app.workers.reaper_tasks.reap_idle_workers")
def reap_idle_workers():
    """
    Scans for online workers that have been idle past the threshold
    and have no active GPU allocations.
    """
    return _run_async(_reap_idle_workers())

async def _reap_idle_workers():
    async with AsyncSessionLocal() as db:
        # 1. Identify idle workers
        # Conditions: status="online", idle_since is not null, now - idle_since > threshold
        threshold_time = datetime.now(timezone.utc) - timedelta(seconds=settings.IDLE_SHUTDOWN_THRESHOLD_SECONDS)
        
        stmt = select(Worker).where(
            Worker.status == "online",
            Worker.idle_since != None,
            Worker.idle_since < threshold_time,
            Worker.termination_requested_at == None
        )
        
        result = await db.execute(stmt)
        idle_workers = result.scalars().all()
        
        reaped_count = 0
        for worker in idle_workers:
            # 2. Double check no active allocations
            alloc_stmt = select(GpuAllocation).where(
                GpuAllocation.worker_id == worker.id,
                GpuAllocation.status == "allocated"
            )
            alloc_result = await db.execute(alloc_stmt)
            if alloc_result.scalar() is None:
                # MARK FOR TERMINATION
                logger.warning(f"Reaper: Marking idle worker {worker.id} for termination (Idle since {worker.idle_since})")
                
                worker.termination_requested_at = datetime.now(timezone.utc)
                worker.termination_reason = "idle_timeout"
                
                # Execute cloud provider hook
                try:
                    termination_provider.request_termination(worker.id)
                except Exception as e:
                    logger.error(f"Reaper: Termination hook failed for {worker.id}: {e}")
                
                reaped_count += 1
        
        if reaped_count > 0:
            await db.commit()
            logger.info(f"Reaper: Successfully marked {reaped_count} idle workers for termination")
        
        return reaped_count
