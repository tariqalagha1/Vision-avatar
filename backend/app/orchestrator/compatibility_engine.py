from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
from typing import Optional

from app.db.models.worker import Worker
from app.db.models.compatibility import CompatibilityMatrix

class CompatibilityEngine:
    """
    Evaluates worker compatibility against the technical matrix.
    Passive evaluation - results are stored but don't block execution unless Enforce is True.
    """

    @staticmethod
    async def evaluate_worker(db: AsyncSession, worker: Worker) -> str:
        """
        Evaluate a worker against the compatibility matrix.
        Returns: "stable", "experimental", "deprecated", "blocked", or "unknown"
        """
        if not worker.engine_version:
            return "unknown"

        result = await db.execute(
            select(CompatibilityMatrix).where(CompatibilityMatrix.engine_version == worker.engine_version)
        )
        rule = result.scalar_one_or_none()

        if not rule:
            logger.warning(f"Compatibility Engine: No rules found for engine version {worker.engine_version}")
            return "unknown"

        # Check CUDA Version
        # Simplistic string comparison, in production we would parse semver
        if worker.cuda_version and worker.cuda_version < rule.min_cuda_version:
            logger.warning(f"Compatibility Engine: Worker {worker.id} CUDA {worker.cuda_version} < Min {rule.min_cuda_version}")
            if rule.status == "stable":
                return "deprecated"

        # Check VRAM
        if worker.gpu_vram and worker.gpu_vram < rule.min_vram:
            logger.warning(f"Compatibility Engine: Worker {worker.id} VRAM {worker.gpu_vram} < Min {rule.min_vram}")
            return "blocked"

        # Check Capabilities
        if rule.required_capabilities:
            worker_caps = set(worker.capabilities or [])
            required_caps = set(rule.required_capabilities)
            
            missing_caps = required_caps - worker_caps
            if missing_caps:
                logger.warning(f"Compatibility Engine: Worker {worker.id} missing required capabilities: {missing_caps}")
                return "blocked"

        result_status = rule.status
        logger.info(f"Compatibility Engine: Worker {worker.id} evaluated as {result_status}")
        
        if result_status == "blocked":
            logger.warning(f"CAUTION: Worker {worker.id} is marked as BLOCKED in compatibility matrix.")

        return result_status
