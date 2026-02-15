"""
Video synthesis endpoints — CRUD + synthesis trigger + progress.
Migrated from Electron IPC: video/save, video/page, video/find, video/make,
                             video/count, video/export, video/remove, video/modify
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from loguru import logger

from app.db.session import get_db
from app.db.models.user import User
from app.db.models.video import Video
from app.api.schemas.video import VideoCreate, VideoUpdate, VideoResponse, VideoPage
from app.api.deps import get_current_user
from app.core.storage import storage
from app.workers.video_tasks import synthesize_video
from app.core.feature_flags import feature_flags
from app.orchestrator.scheduler import scheduler
from app.db.models.job_metadata import JobMetadata

router = APIRouter()


@router.post("/", response_model=VideoResponse, status_code=status.HTTP_201_CREATED)
async def create_video(
    video_in: VideoCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a new video synthesis job (draft).
    Replaces Electron IPC: video/save
    """
    video = Video(
        name=video_in.name,
        model_id=video_in.model_id,
        text_content=video_in.text_content,
        voice_id=video_in.voice_id,
        external_voice_id=video_in.external_voice_id,
        status="draft",
        owner_id=current_user.id,
    )
    db.add(video)
    await db.commit()
    await db.refresh(video)
    return video


@router.post("/{video_id}/upload-audio", response_model=VideoResponse)
async def upload_audio(
    video_id: int,
    audio: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a custom audio file for a video instead of using TTS."""
    result = await db.execute(
        select(Video).where(Video.id == video_id, Video.owner_id == current_user.id)
    )
    video = result.scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    audio_path = await storage.upload(
        audio.file,
        audio.filename,
        folder=f"users/{current_user.id}/audio",
    )
    video.audio_path = audio_path
    await db.commit()
    await db.refresh(video)
    return video


@router.get("/", response_model=VideoPage)
async def list_videos(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    name: str = Query("", description="Filter by name"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List videos with pagination.
    Replaces Electron IPC: video/page
    """
    base_query = select(Video).where(Video.owner_id == current_user.id)
    if name:
        base_query = base_query.where(Video.name.ilike(f"%{name}%"))

    # Count
    count_result = await db.execute(
        select(func.count()).select_from(base_query.subquery())
    )
    total = count_result.scalar()

    # Paginate
    offset = (page - 1) * page_size
    result = await db.execute(
        base_query.order_by(Video.created_at.desc()).offset(offset).limit(page_size)
    )
    videos = result.scalars().all()

    # Enrich with URLs
    video_responses = []
    for v in videos:
        resp = VideoResponse.model_validate(v)
        if v.file_path:
            resp.file_url = storage.get_url(v.file_path)
        video_responses.append(resp)

    return VideoPage(total=total, list=video_responses)


@router.get("/count")
async def count_videos(
    name: str = Query("", description="Filter by name"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Count videos.
    Replaces Electron IPC: video/count
    """
    query = select(func.count()).select_from(Video).where(
        Video.owner_id == current_user.id
    )
    if name:
        query = query.where(Video.name.ilike(f"%{name}%"))

    result = await db.execute(query)
    return {"count": result.scalar()}


@router.get("/{video_id}", response_model=VideoResponse)
async def get_video(
    video_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get a specific video.
    Replaces Electron IPC: video/find
    """
    result = await db.execute(
        select(Video).where(Video.id == video_id, Video.owner_id == current_user.id)
    )
    video = result.scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    resp = VideoResponse.model_validate(video)
    if video.file_path:
        resp.file_url = storage.get_url(video.file_path)
    return resp


@router.patch("/{video_id}", response_model=VideoResponse)
async def update_video(
    video_id: int,
    video_in: VideoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Update a video's metadata.
    Replaces Electron IPC: video/modify
    """
    result = await db.execute(
        select(Video).where(Video.id == video_id, Video.owner_id == current_user.id)
    )
    video = result.scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    update_data = video_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(video, field, value)

    await db.commit()
    await db.refresh(video)
    return video


@router.post("/{video_id}/synthesize", response_model=VideoResponse)
async def make_video(
    video_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Trigger video synthesis (async via Celery).
    Replaces Electron IPC: video/make
    """
    result = await db.execute(
        select(Video).where(Video.id == video_id, Video.owner_id == current_user.id)
    )
    video = result.scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    if video.status in ("pending", "waiting"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Video synthesis already in progress",
        )

    # Update status to waiting
    video.status = "waiting"
    video.message = None
    video.progress = 0
    await db.commit()
    await db.refresh(video)

    # --- Job Metadata ---
    # Populate metadata for intelligent orchestration (additive only)
    job_meta = JobMetadata(
        video_id=video.id,
        required_vram=8, # default for render
        required_capabilities=["synthesis"],
        priority=1 if not current_user.is_superuser else 5, # basic tiering
        status="queued"
    )
    db.add(job_meta)
    await db.commit()
    logger.info(f"Orchestration: Created job metadata for video_id={video.id}, job_id={job_meta.id}")
    # --------------------

    # --- Shadow Scheduler (Simulation Only) ---
    if feature_flags.FF_SCHEDULER_SHADOW:
        await scheduler.simulate_schedule(
            db=db,
            job_metadata=job_meta
        )
    # ------------------------------------------

    # --- Execution Routing ---
    if feature_flags.FF_EXECUTION_MODE == "legacy":
        task = synthesize_video.delay(video.id, current_user.id)
    elif feature_flags.FF_EXECUTION_MODE == "hybrid":
        # Deterministic bucketing: hash job_id to decide routing
        bucket = hash(str(job_meta.id)) % 100
        if bucket < feature_flags.FF_HYBRID_PERCENT:
            from app.workers.video_tasks_orchestrated import synthesize_video_orchestrated
            logger.info(
                f"HYBRID MODE: Routing to ORCHESTRATED task "
                f"(bucket={bucket} < {feature_flags.FF_HYBRID_PERCENT}%) "
                f"for video_id={video.id}, job_id={job_meta.id}"
            )
            task = synthesize_video_orchestrated.delay(str(job_meta.id))
        else:
            logger.info(
                f"HYBRID MODE: Routing to LEGACY task "
                f"(bucket={bucket} >= {feature_flags.FF_HYBRID_PERCENT}%) "
                f"for video_id={video.id}"
            )
            task = synthesize_video.delay(video.id, current_user.id)
    elif feature_flags.FF_EXECUTION_MODE == "orchestrator":
        from app.workers.video_tasks_orchestrated import synthesize_video_orchestrated
        logger.info(f"ORCHESTRATOR MODE: Routing to orchestrated task for video_id={video.id}, job_id={job_meta.id}")
        task = synthesize_video_orchestrated.delay(str(job_meta.id))
    else:
        logger.warning(f"Unknown FF_EXECUTION_MODE: {feature_flags.FF_EXECUTION_MODE}. Falling back to legacy.")
        task = synthesize_video.delay(video.id, current_user.id)
    # -------------------------

    video.celery_task_id = task.id
    await db.commit()
    await db.refresh(video)

    logger.info(f"Video synthesis dispatched: video_id={video.id}, task_id={task.id}")
    return video


@router.get("/{video_id}/download")
async def download_video(
    video_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Download a synthesized video file.
    Replaces Electron IPC: video/export
    """
    result = await db.execute(
        select(Video).where(Video.id == video_id, Video.owner_id == current_user.id)
    )
    video = result.scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    if not video.file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video file not available",
        )

    file_data = await storage.download(video.file_path)
    filename = video.name or f"video_{video.id}.mp4"

    return StreamingResponse(
        iter([file_data]),
        media_type="video/mp4",
        headers={"Content-Disposition": f'attachment; filename="{filename}.mp4"'},
    )


@router.delete("/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_video(
    video_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Delete a video and its associated files.
    Replaces Electron IPC: video/remove
    """
    result = await db.execute(
        select(Video).where(Video.id == video_id, Video.owner_id == current_user.id)
    )
    video = result.scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    # Delete associated files
    if video.file_path:
        await storage.delete(video.file_path)
    if video.audio_path:
        await storage.delete(video.audio_path)

    await db.delete(video)
    await db.commit()
