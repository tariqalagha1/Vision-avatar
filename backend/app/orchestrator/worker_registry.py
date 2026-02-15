from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
from typing import List

from app.db.models.worker import Worker

from app.core.feature_flags import feature_flags
from app.orchestrator.compatibility_engine import CompatibilityEngine

class WorkerRegistry:
    """
    Manages registration and heartbeat tracking for GPU workers.
    Passively monitors worker availability without affecting job routing yet.
    """
    
    @staticmethod
    async def register_worker(db: AsyncSession, worker_data: dict) -> Worker:
        """Register a new worker or update an existing one."""
        worker_id = worker_data.get("id")
        result = await db.execute(select(Worker).where(Worker.id == worker_id))
        worker = result.scalar_one_or_none()
        
        # Use timezone-aware UTC datetime
        now = datetime.now(timezone.utc)
        
        if not worker:
            worker = Worker(**worker_data, status="online", last_heartbeat=now)
            db.add(worker)
            logger.info(f"Worker Registry: New worker registered: {worker_id}")
        else:
            # Update dynamic fields
            for key, value in worker_data.items():
                if hasattr(worker, key):
                    setattr(worker, key, value)
            worker.status = "online"
            worker.last_heartbeat = now
            logger.info(f"Worker Registry: Worker updated: {worker_id}")
            
        # Passive Compatibility Check
        if feature_flags.FF_COMPATIBILITY_CHECK:
            worker.compatibility_status = await CompatibilityEngine.evaluate_worker(db, worker)
            
        await db.commit()
        await db.refresh(worker)
        return worker

    @staticmethod
    async def update_heartbeat(db: AsyncSession, worker_id: str):
        """Update the last heartbeat timestamp for a worker."""
        result = await db.execute(select(Worker).where(Worker.id == worker_id))
        worker = result.scalar_one_or_none()
        
        if worker:
            worker.last_heartbeat = datetime.now(timezone.utc)
            worker.status = "online"
            
            # Update compatibility status on heartbeat too
            if feature_flags.FF_COMPATIBILITY_CHECK:
                worker.compatibility_status = await CompatibilityEngine.evaluate_worker(db, worker)
                
            await db.commit()
            logger.debug(f"Worker Registry: Heartbeat from {worker_id}")
        else:
            logger.warning(f"Worker Registry: Heartbeat from unknown worker {worker_id}")

    @staticmethod
    async def mark_offline_if_timeout(db: AsyncSession, timeout_seconds: int = 60):
        """
        Mark workers as offline if they haven't sent a heartbeat within the timeout period.
        Passive logic for cleanup.
        """
        # Note: In a full implementation, this would be a bulk update query.
        # For now, we perform local validation when listing or via a background task.
        pass
