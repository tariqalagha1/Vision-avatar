"""
AvatarModel — represents a trained face2face avatar model.
Migrated from the Electron SQLite `f2f_model` table.
"""

from datetime import datetime
from sqlalchemy import String, Integer, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AvatarModel(Base):
    __tablename__ = "avatar_models"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    video_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    audio_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    voice_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("voices.id"), nullable=True)
    owner_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    owner = relationship("User", back_populates="avatar_models")
    voice = relationship("Voice", foreign_keys=[voice_id])
    videos = relationship("Video", back_populates="model", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<AvatarModel(id={self.id}, name={self.name})>"
