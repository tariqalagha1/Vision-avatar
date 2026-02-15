"""
Voice — represents a cloned voice profile.
Migrated from the Electron SQLite `voice` table.
"""

from datetime import datetime
from sqlalchemy import String, Integer, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Voice(Base):
    __tablename__ = "voices"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    origin_audio_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    lang: Mapped[str] = mapped_column(String(10), default="en")
    asr_format_audio_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    reference_audio_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    owner = relationship("User", back_populates="voices")

    def __repr__(self) -> str:
        return f"<Voice(id={self.id}, lang={self.lang})>"
