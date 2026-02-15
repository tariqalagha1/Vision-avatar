from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.db.session import get_db
from app.db.models.worker import Worker
from app.api.schemas.worker import WorkerRegister, WorkerHeartbeat, WorkerResponse, TerminationStatusResponse
from app.orchestrator.worker_registry import WorkerRegistry

router = APIRouter()

@router.post("/register", response_model=WorkerResponse)
async def register_worker(
    worker_in: WorkerRegister,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a GPU worker in the system.
    Passive registration for monitoring purposes.
    """
    return await WorkerRegistry.register_worker(db, worker_in.model_dump())

@router.post("/heartbeat")
async def heartbeat(
    data: WorkerHeartbeat,
    db: AsyncSession = Depends(get_db)
):
    """
    Update worker heartbeat.
    """
    await WorkerRegistry.update_heartbeat(db, data.id)
    return {"status": "ok", "timestamp": "now"}

@router.get("/termination-status", response_model=TerminationStatusResponse)
async def get_termination_status(
    worker_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Check if a worker has been marked for termination.
    Workers poll this to know when to gracefully exit.
    """
    stmt = select(Worker).where(Worker.id == worker_id)
    result = await db.execute(stmt)
    worker = result.scalar_one_or_none()
    
    if not worker:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Worker not found")
        
    return TerminationStatusResponse(
        worker_id=worker.id,
        termination_requested=worker.termination_requested_at is not None,
        termination_requested_at=worker.termination_requested_at,
        termination_reason=worker.termination_reason
    )

@router.get("/", response_model=List[WorkerResponse])
async def list_workers(
    db: AsyncSession = Depends(get_db)
):
    """
    List all registered workers and their status.
    """
    result = await db.execute(select(Worker).order_by(Worker.last_heartbeat.desc()))
    return result.scalars().all()
