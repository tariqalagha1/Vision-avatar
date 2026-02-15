import uuid
from datetime import datetime
from sqlalchemy import String, Integer, ForeignKey, DateTime, func, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class GpuAllocation(Base):
    __tablename__ = "gpu_allocations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    worker_id: Mapped[str] = mapped_column(String(255), ForeignKey("workers.id"), nullable=False, index=True)
    gpu_id: Mapped[int] = mapped_column(Integer, nullable=False)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_metadata.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default="allocated")  # allocated, released
    allocated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    released_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    worker = relationship("Worker")
    job = relationship("JobMetadata")

    def __repr__(self) -> str:
        return f"<GpuAllocation(id={self.id}, worker={self.worker_id}, gpu={self.gpu_id}, status={self.status})>"
