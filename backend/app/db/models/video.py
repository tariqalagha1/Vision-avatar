"""
Video — represents a video synthesis job and its result.
Migrated from the Electron SQLite `video` table.
"""

from datetime import datetime
from sqlalchemy import String, Integer, Float, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Video(Base):
    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="draft", index=True
    )  # draft, waiting, pending, success, failed
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    model_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("avatar_models.id"), nullable=True
    )
    voice_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("voices.id"), nullable=True
    )
    external_voice_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    audio_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    text_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    param: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON string
    code: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    celery_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    owner = relationship("User", back_populates="videos")
    model = relationship("AvatarModel", back_populates="videos")
    voice = relationship("Voice", foreign_keys=[voice_id])

    def __repr__(self) -> str:
        return f"<Video(id={self.id}, name={self.name}, status={self.status})>"
