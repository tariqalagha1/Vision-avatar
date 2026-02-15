"""
Worker Jobs API — Pull-based job dispatch for remote GPU Worker Agents.
Workers authenticate via X-Worker-Token header and can:
  - Claim pending jobs (POST /claim)
  - Report progress (POST /progress)
  - Report completion/failure (POST /complete)
"""

import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, update, or_
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.db.session import get_db
from app.db.models.job_metadata import JobMetadata
from app.api.deps import verify_worker_token
from app.orchestrator.gpu_lock_manager import gpu_lock_manager


router = APIRouter()


# ─── Request / Response Schemas ───────────────────────────────────────────────

class GpuInfo(BaseModel):
    id: int
    vram: int
    status: str = "idle"


class ClaimRequest(BaseModel):
    worker_id: str
    max_vram: int = 24
    capabilities: List[str] = ["synthesis"]
    gpus: Optional[List[GpuInfo]] = None


class ClaimResponse(BaseModel):
    job_id: str
    video_id: int
    required_vram: int
    required_capabilities: List[str]
    assigned_gpu_id: int
    priority: int
    retry_count: int
    estimated_runtime: Optional[int] = None


class ProgressRequest(BaseModel):
    job_id: str
    status: str = "running"
    message: Optional[str] = None


class CompleteRequest(BaseModel):
    job_id: str
    status: str  # "completed" or "failed"
    result_url: Optional[str] = None
    error_message: Optional[str] = None


class JobResponse(BaseModel):
    job_id: str
    status: str
    message: Optional[str] = None


# ─── Endpoints ────────────────────────────────────────────────────────────────

from app.db.models.worker import Worker
from sqlalchemy.dialects.postgresql import insert as pg_insert

@router.post("/claim", response_model=ClaimResponse)
async def claim_job(
    req: ClaimRequest,
    db: AsyncSession = Depends(get_db),
    _token: str = Depends(verify_worker_token),
):
    """
    Pull-based job claim. Worker calls this to get the next eligible job.
    The job is atomically assigned to this worker.
    """
    try:
        logger.info(f"Worker {req.worker_id} requesting job (VRAM={req.max_vram}, caps={req.capabilities})")

        # 0. Register/Update Worker (Upsert)
        # This ensures the worker exists for foreign keys and tracks liveness
        # 0. Register/Update Worker (Upsert)
        now = datetime.now(timezone.utc)
        insert_stmt = pg_insert(Worker).values(
            id=req.worker_id,
            status="online",
            capabilities=req.capabilities,
            gpu_vram=req.max_vram,
            last_heartbeat=now,
            last_seen_at=now,
            idle_since=now,
        )
        upsert_stmt = insert_stmt.on_conflict_do_update(
            index_elements=['id'],
            set_={
                'status': "online",
                'capabilities': req.capabilities,
                'gpu_vram': req.max_vram,
                'last_heartbeat': now,
                'last_seen_at': now,
            }
        )
        await db.execute(upsert_stmt)
        await db.commit()

        # Helper to mark idle if needed
        async def mark_idle_if_no_locks():
            active_locks = await gpu_lock_manager.count_active_allocations(db, req.worker_id)
            if active_locks == 0:
                # Set idle_since if it's currently null
                check_stmt = select(Worker.idle_since).where(Worker.id == req.worker_id)
                curr_idle = (await db.execute(check_stmt)).scalar()
                if curr_idle is None:
                    await db.execute(update(Worker).where(Worker.id == req.worker_id).values(idle_since=datetime.now(timezone.utc)))
                    await db.commit()

        # 1. Fetch queued jobs



        # 1. Fetch queued jobs, ordered by priority desc + oldest first
        # Respecting next_retry_at for exponential backoff
        now_ts = datetime.now(timezone.utc)
        stmt = (
            select(JobMetadata)
            .where(
                JobMetadata.status == "queued",
                or_(
                    JobMetadata.next_retry_at == None,
                    JobMetadata.next_retry_at <= now_ts
                )
            )
            .order_by(JobMetadata.priority.desc(), JobMetadata.created_at.asc())
        )
        result = await db.execute(stmt)
        pending_jobs = result.scalars().all()

        if not pending_jobs:
            await mark_idle_if_no_locks()
            logger.debug(f"Worker {req.worker_id}: No jobs in queue.")
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No pending jobs")

        # 2. Get currently locked GPUs across the system
        locked_gpus = await gpu_lock_manager.get_locked_gpus(db)
        
        # 3. Determine available GPUs on THIS worker
        worker_caps = set(req.capabilities)
        if req.gpus:
            # Multi-GPU worker
            eligible_gpus = [
                g for g in req.gpus 
                if g.status == "idle" and (req.worker_id, g.id) not in locked_gpus
            ]
        else:
            # Single-virtual-GPU fallback
            active_allocs = [l for l in locked_gpus if l[0] == req.worker_id]
            if not active_allocs:
                eligible_gpus = [GpuInfo(id=0, vram=req.max_vram)]
            else:
                eligible_gpus = []

        if not eligible_gpus:
            await mark_idle_if_no_locks()
            logger.info(f"Worker {req.worker_id}: Rejection - No free GPUs available on worker.")
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No idle GPUs on worker")

        # 4. Find best matching job (Eligibility Scoring)
        selected_job = None
        selected_gpu = None
        
        for job in pending_jobs:
            # Rule: Capabilities match
            required_caps = set(job.required_capabilities or [])
            if not required_caps.issubset(worker_caps):
                logger.trace(f"Worker {req.worker_id}: Skipping job={job.id} (Capabilities mismatch)")
                continue

            # Rule: VRAM sufficiency
            possible_gpus = [g for g in eligible_gpus if g.vram >= job.required_vram]
            if not possible_gpus:
                logger.trace(f"Worker {req.worker_id}: Skipping job={job.id} (Insufficient VRAM on any free GPU)")
                continue
            
            # Found a match
            selected_job = job
            selected_gpu = possible_gpus[0] # Pick first eligible GPU
            break

        if not selected_job:
            await mark_idle_if_no_locks()
            logger.info(f"Worker {req.worker_id}: No compatible jobs found (VRAM/Capabilities).")
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No compatible jobs")

        # 5. ATOMIC CLAIM (Inside Transaction)
        # Re-fetch job with FOR UPDATE to prevent race with other workers
        lock_stmt = select(JobMetadata).where(JobMetadata.id == selected_job.id, JobMetadata.status == "queued").with_for_update()
        lock_result = await db.execute(lock_stmt)
        locked_job = lock_result.scalar_one_or_none()
        
        if not locked_job:
            logger.warning(f"Worker {req.worker_id}: Claim race lost for job={selected_job.id}")
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Job claimed by someone else")

        # Update Job
        now = datetime.now(timezone.utc)
        locked_job.status = "running"
        locked_job.assigned_worker_id = req.worker_id
        locked_job.assigned_gpu_id = selected_gpu.id
        locked_job.assigned_at = now
        locked_job.heartbeat_at = now
        
        # Clear Worker Idle state
        w_stmt = update(Worker).where(Worker.id == req.worker_id).values(
            idle_since=None,
            termination_requested_at=None,
            termination_reason=None
        )
        await db.execute(w_stmt)
        
        # Create GPU Allocation Lock
        try:
            await gpu_lock_manager.allocate_gpu(
                db=db,
                worker_id=req.worker_id,
                gpu_id=selected_gpu.id,
                job_id=locked_job.id,
            )
        except Exception as lock_err:
            logger.error(f"Worker {req.worker_id}: Final lock check failed - {lock_err}")
            await db.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="GPU already in use")

        await db.commit()

        logger.info(
            f"Worker {req.worker_id} successfully CLAIMED job={locked_job.id} "
            f"video={locked_job.video_id} GPU={selected_gpu.id}"
        )

        return ClaimResponse(
            job_id=str(locked_job.id),
            video_id=locked_job.video_id,
            required_vram=locked_job.required_vram,
            required_capabilities=locked_job.required_capabilities or [],
            assigned_gpu_id=selected_gpu.id,
            priority=locked_job.priority,
            retry_count=locked_job.retry_count,
            estimated_runtime=locked_job.estimated_runtime,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error in claim_job")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/progress", response_model=JobResponse)
async def report_progress(
    req: ProgressRequest,
    db: AsyncSession = Depends(get_db),
    _token: str = Depends(verify_worker_token),
):
    """
    Worker reports progress/heartbeat for an active job.
    """
    job_id = uuid.UUID(req.job_id)
    stmt = select(JobMetadata).where(JobMetadata.id == job_id)
    result = await db.execute(stmt)
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    if job.status != "running":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Job is not running (current status: {job.status})"
        )
     # Update job heartbeat
    job.heartbeat_at = datetime.now(timezone.utc)
    job.progress = req.progress
    if req.message:
        job.error_message = req.message  # Use the generic message field for status updates
    
    # Update worker state
    if job.assigned_worker_id:
        now = datetime.now(timezone.utc)
        w_stmt = (
            update(Worker)
            .where(Worker.id == job.assigned_worker_id)
            .values(
                last_seen_at=now,
                status="online",
                termination_requested_at=None, # Clear termination if they're checking in
                termination_reason=None
            )
        )
        await db.execute(w_stmt)

    await db.commit()

    logger.debug(f"Heartbeat received for job={job_id}")

    return JobResponse(job_id=str(job_id), status="running", message="Heartbeat recorded")


@router.post("/complete", response_model=JobResponse)
async def complete_job(
    req: CompleteRequest,
    db: AsyncSession = Depends(get_db),
    _token: str = Depends(verify_worker_token),
):
    """
    Worker reports job completion or failure.
    Releases GPU lock and updates job metadata.
    """
    if req.status not in ("completed", "failed"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be 'completed' or 'failed'"
        )

    job_id = uuid.UUID(req.job_id)
    stmt = select(JobMetadata).where(JobMetadata.id == job_id)
    result = await db.execute(stmt)
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    if job.status != "running":
        logger.warning(f"Idempotency: Rejecting completion for job {job_id} because status is {job.status}")
        return JobResponse.model_validate(job)

    # Update job metadata
    job.status = req.status
    if req.result_url:
        job.result_url = req.result_url
    if req.error_message:
        job.error_message = req.error_message
    
    # Update associated Video record
    from app.db.models.video import Video
    v_stmt = select(Video).where(Video.id == job.video_id)
    v_result = await db.execute(v_stmt)
    video = v_result.scalar_one_or_none()
    
    if video:
        if req.status == "completed":
            video.status = "success"
            video.progress = 100
            if req.result_url:
                video.file_path = req.result_url
        elif req.status == "failed":
            video.status = "failed"
            if req.error_message:
                video.message = req.error_message

    await db.commit()

    # Release GPU lock
    try:
        await gpu_lock_manager.release_gpu(db, job_id)
        
        # Track worker idleness
        if job.assigned_worker_id:
            active_locks = await gpu_lock_manager.count_active_allocations(db, job.assigned_worker_id)
            now = datetime.now(timezone.utc)
            
            w_stmt = (
                update(Worker)
                .where(Worker.id == job.assigned_worker_id)
                .values(
                    last_job_completed_at=now,
                    idle_since=now if active_locks == 0 else Worker.idle_since
                )
            )
            await db.execute(w_stmt)
            await db.commit()
            
    except Exception as e:
        logger.error(f"Failed to release GPU lock or update worker idle status for job={job_id}: {e}")

    logger.info(f"Job {job_id} marked as {req.status} by worker {job.assigned_worker_id}")

    return JobResponse(
        job_id=str(job_id),
        status=req.status,
        message=f"Job {req.status}" + (f": {req.error_message}" if req.error_message else ""),
    )


# ─── Payload Endpoint ────────────────────────────────────────────────────────

class VoicePayload(BaseModel):
    voice_id: Optional[int] = None
    external_voice_id: Optional[str] = None
    lang: Optional[str] = None
    asr_format_audio_url: Optional[str] = None
    reference_audio_text: Optional[str] = None


class JobPayload(BaseModel):
    job_id: str
    video_id: int
    text_content: Optional[str] = None
    audio_path: Optional[str] = None
    source_video_url: Optional[str] = None
    source_video_path: Optional[str] = None
    model_name: Optional[str] = None
    model_id: Optional[int] = None
    voice: Optional[VoicePayload] = None
    required_vram: int = 8
    required_capabilities: List[str] = []
    assigned_gpu_id: Optional[int] = None
    owner_id: Optional[int] = None


@router.get("/{job_id}/payload", response_model=JobPayload)
async def get_job_payload(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    _token: str = Depends(verify_worker_token),
):
    """
    Returns all data a remote worker needs to execute a job.
    """
    from app.db.models.video import Video
    from app.db.models.avatar_model import AvatarModel
    from app.db.models.voice import Voice
    from app.core.storage import storage

    uid = uuid.UUID(job_id)
    stmt = select(JobMetadata).where(JobMetadata.id == uid)
    result = await db.execute(stmt)
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    # Load video
    v_stmt = select(Video).where(Video.id == job.video_id)
    v_result = await db.execute(v_stmt)
    video = v_result.scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    # Load model
    source_video_url = None
    source_video_path = None
    model_name = None
    if video.model_id:
        m_stmt = select(AvatarModel).where(AvatarModel.id == video.model_id)
        m_result = await db.execute(m_stmt)
        model = m_result.scalar_one_or_none()
        if model:
            model_name = model.name
            if model.video_path:
                source_video_path = model.video_path
                try:
                    source_video_url = storage.get_url(model.video_path)
                except Exception:
                    pass

    # Load voice
    voice_payload = None
    voice_id_to_load = video.voice_id
    if not voice_id_to_load and video.model_id:
        # Fallback to model's default voice
        if model and model.voice_id:
            voice_id_to_load = model.voice_id

    if voice_id_to_load:
        vo_stmt = select(Voice).where(Voice.id == voice_id_to_load)
        vo_result = await db.execute(vo_stmt)
        voice_obj = vo_result.scalar_one_or_none()
        if voice_obj:
            voice_payload = VoicePayload(
                voice_id=voice_obj.id,
                external_voice_id=video.external_voice_id,
                lang=voice_obj.lang,
                asr_format_audio_url=voice_obj.asr_format_audio_url,
                reference_audio_text=voice_obj.reference_audio_text,
            )
    elif video.external_voice_id:
        voice_payload = VoicePayload(external_voice_id=video.external_voice_id)

    logger.info(f"Payload served for job={job_id}, video_id={video.id}")

    return JobPayload(
        job_id=str(job.id),
        video_id=video.id,
        text_content=video.text_content,
        audio_path=video.audio_path,
        source_video_url=source_video_url,
        source_video_path=source_video_path,
        model_name=model_name,
        model_id=video.model_id,
        voice=voice_payload,
        required_vram=job.required_vram,
        required_capabilities=job.required_capabilities or [],
        assigned_gpu_id=job.assigned_gpu_id,
        owner_id=video.owner_id,
    )
