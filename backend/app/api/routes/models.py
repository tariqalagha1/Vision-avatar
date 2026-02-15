"""
Avatar Model endpoints — CRUD + training.
Migrated from Electron IPC: model/addModel, model/page, model/find, model/count, model/remove
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.session import get_db
from app.db.models.user import User
from app.db.models.avatar_model import AvatarModel
from app.api.schemas.avatar_model import AvatarModelResponse, AvatarModelPage
from app.api.deps import get_current_user
from app.core.storage import storage
from app.workers.voice_tasks import train_voice_model

router = APIRouter()


@router.post("/", response_model=AvatarModelResponse, status_code=status.HTTP_201_CREATED)
async def create_model(
    name: str = Form(...),
    video: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a new avatar model by uploading a training video.
    This triggers async voice training via Celery.
    Replaces Electron IPC: model/addModel
    """
    # Upload video to storage
    video_path = await storage.upload(
        video.file,
        video.filename,
        folder=f"users/{current_user.id}/models",
    )

    # Create model record
    model = AvatarModel(
        name=name,
        video_path=video_path,
        owner_id=current_user.id,
    )
    db.add(model)
    await db.commit()
    await db.refresh(model)

    # Trigger async voice training task
    train_voice_model.delay(model.id, current_user.id)

    return model


@router.get("/", response_model=AvatarModelPage)
async def list_models(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    name: str = Query("", description="Filter by name"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List avatar models with pagination.
    Replaces Electron IPC: model/page
    """
    base_query = select(AvatarModel).where(
        AvatarModel.owner_id == current_user.id
    )
    if name:
        base_query = base_query.where(AvatarModel.name.ilike(f"%{name}%"))

    # Count
    count_result = await db.execute(
        select(func.count()).select_from(base_query.subquery())
    )
    total = count_result.scalar()

    # Paginate
    offset = (page - 1) * page_size
    result = await db.execute(
        base_query.order_by(AvatarModel.created_at.desc()).offset(offset).limit(page_size)
    )
    models = result.scalars().all()

    # Enrich with URLs
    model_responses = []
    for m in models:
        resp = AvatarModelResponse.model_validate(m)
        if m.video_path:
            resp.video_url = storage.get_url(m.video_path)
        model_responses.append(resp)

    return AvatarModelPage(total=total, list=model_responses)


@router.get("/count")
async def count_models(
    name: str = Query("", description="Filter by name"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Count avatar models.
    Replaces Electron IPC: model/count
    """
    query = select(func.count()).select_from(AvatarModel).where(
        AvatarModel.owner_id == current_user.id
    )
    if name:
        query = query.where(AvatarModel.name.ilike(f"%{name}%"))

    result = await db.execute(query)
    return {"count": result.scalar()}


@router.get("/{model_id}", response_model=AvatarModelResponse)
async def get_model(
    model_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get a specific avatar model.
    Replaces Electron IPC: model/find
    """
    result = await db.execute(
        select(AvatarModel).where(
            AvatarModel.id == model_id,
            AvatarModel.owner_id == current_user.id,
        )
    )
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found")

    resp = AvatarModelResponse.model_validate(model)
    if model.video_path:
        resp.video_url = storage.get_url(model.video_path)
    return resp


@router.delete("/{model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_model(
    model_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Delete an avatar model and its associated files.
    Replaces Electron IPC: model/remove
    """
    result = await db.execute(
        select(AvatarModel).where(
            AvatarModel.id == model_id,
            AvatarModel.owner_id == current_user.id,
        )
    )
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found")

    # Delete associated files
    if model.video_path:
        await storage.delete(model.video_path)
    if model.audio_path:
        await storage.delete(model.audio_path)

    await db.delete(model)
    await db.commit()
