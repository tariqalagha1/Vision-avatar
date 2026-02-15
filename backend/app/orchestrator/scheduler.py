"""
Multi-GPU-Aware Scheduler (Shadow Mode)
Simulates scheduling decisions across a fleet of GPU workers.
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.db.models.worker import Worker
from app.db.models.job_metadata import JobMetadata
from app.orchestrator.gpu_lock_manager import gpu_lock_manager

class Scheduler:
    """
    Handles GPU allocation logic in shadow mode.
    Goal: Find the best GPU across online and compatible workers.
    """

    @staticmethod
    async def simulate_schedule(
        db: AsyncSession,
        required_vram: int = 8,
        required_capabilities: List[str] = ["synthesis"],
        job_type: str = "render",
        job_metadata: Optional[JobMetadata] = None
    ) -> Dict[str, Any]:
        """
        Simulates a scheduling decision.
        Returns a dictionary with worker_id, gpu_id, and reasoning.
        """
        # If metadata is provided, override defaults
        if job_metadata:
            required_vram = job_metadata.required_vram
            required_capabilities = job_metadata.required_capabilities
            job_type = "render"  # or inferred

        logger.info(f"Scheduler (SHADOW): Simulating schedule (VRAM: {required_vram}, Caps: {required_capabilities})")

        # 1. Fetch locked GPUs to exclude
        locked_gpus = await gpu_lock_manager.get_locked_gpus(db)
        if locked_gpus:
            logger.info(f"Scheduler (SHADOW): {len(locked_gpus)} GPU(s) currently locked: {locked_gpus}")

        # 2. Fetch Online & Non-Blocked Workers
        stmt = select(Worker).where(
            Worker.status == "online",
            Worker.compatibility_status != "blocked"
        )
        result = await db.execute(stmt)
        workers = result.scalars().all()

        if not workers:
            return {"error": "No online and compatible workers available", "decision": None}

        candidates = []
        required_caps_set = set(required_capabilities)

        for worker in workers:
            # 3. Capability Match
            worker_caps = set(worker.capabilities or [])
            if not required_caps_set.issubset(worker_caps):
                logger.debug(f"Scheduler (SHADOW): Worker {worker.id} filtered out (Missing caps: {required_caps_set - worker_caps})")
                continue

            # 4. GPU Evaluation with lock awareness
            gpus = worker.gpus or [
                {"id": 0, "vram": worker.gpu_vram or 0, "status": "idle"}
            ]

            available_count = 0
            locked_count = 0

            for gpu in gpus:
                gpu_key = (worker.id, gpu.get("id"))

                # Skip locked GPUs
                if gpu_key in locked_gpus:
                    locked_count += 1
                    logger.debug(f"Scheduler (SHADOW): Worker {worker.id} GPU {gpu.get('id')} LOCKED — skipping")
                    continue

                # Check status and VRAM
                if gpu.get("status") == "idle" and gpu.get("vram", 0) >= required_vram:
                    available_count += 1
                    candidates.append({
                        "worker_id": worker.id,
                        "gpu_id": gpu.get("id"),
                        "vram": gpu.get("vram", 0),
                        "gpu_model": worker.gpu_model
                    })

            logger.info(f"Scheduler (SHADOW): Worker {worker.id} — {available_count} available, {locked_count} locked")

        if not candidates:
            logger.warning("Scheduler (SHADOW): No GPUs available matching requirements")
            return {"error": "No GPUs available matching requirements", "decision": None}

        # 5. Rank: closest VRAM fit (ascending), idle-first already filtered
        candidates.sort(key=lambda x: x["vram"])

        selected = candidates[0]

        decision = {
            "worker_id": selected["worker_id"],
            "gpu_id": selected["gpu_id"],
            "gpu_model": selected["gpu_model"],
            "vram": selected["vram"],
            "candidates_count": len(candidates)
        }

        logger.info(f"Scheduler Decision (SHADOW): Worker {decision['worker_id']} GPU {decision['gpu_id']} ({decision['gpu_model']})")
        return {"status": "success", "decision": decision}

# Global singleton for shadow scheduling
scheduler = Scheduler()
