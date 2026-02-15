from datetime import datetime
from sqlalchemy import String, Integer, DateTime, func, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

class Worker(Base):
    __tablename__ = "workers"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    status: Mapped[str] = mapped_column(String(50), default="offline") # online, offline
    gpu_model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    gpu_vram: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cuda_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    engine_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    capabilities: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    gpus: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    last_heartbeat: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    compatibility_status: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    # Idle & Termination Lifecycle
    last_job_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    idle_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    termination_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    termination_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    # Preemption & Health Tracking
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)
    last_failure_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"<Worker(id={self.id}, status={self.status})>"
