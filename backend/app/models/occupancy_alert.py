from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class OccupancyAlert(Base):
    __tablename__ = "occupancy_alerts"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    space_id: Mapped[int] = mapped_column(
        ForeignKey("spaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    alert_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    severity: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    message: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    occupancy_count: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    capacity: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="OPEN"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    space = relationship(
        "Space", back_populates="alerts"
    )