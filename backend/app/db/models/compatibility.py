from sqlalchemy import String, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class CompatibilityMatrix(Base):
    __tablename__ = "compatibility_matrix"

    engine_version: Mapped[str] = mapped_column(String(50), primary_key=True)
    min_cuda_version: Mapped[str] = mapped_column(String(50))
    min_vram: Mapped[int] = mapped_column(Integer)
    required_capabilities: Mapped[list[str]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(50)) # stable, experimental, deprecated, blocked

    def __repr__(self) -> str:
        return f"<CompatibilityMatrix(engine={self.engine_version}, status={self.status})>"
