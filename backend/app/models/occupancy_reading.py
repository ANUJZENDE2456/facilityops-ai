from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class OccupancyReading(Base):
    __tablename__ = "occupancy_readings"

    __table_args__ = (
        UniqueConstraint(
            "space_id",
            "recorded_at",
            name="uq_occupancy_space_timestamp",
        ),
        CheckConstraint(
            "occupancy_count >= 0",
            name="ck_occupancy_non_negative",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    space_id: Mapped[int] = mapped_column(
        ForeignKey("spaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    occupancy_count: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    source: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="SYNTHETIC",
    )

    space = relationship(
        "Space", back_populates="readings"
    )