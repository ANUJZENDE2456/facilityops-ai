from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Space(Base):
    __tablename__ = "spaces"

    __table_args__ = (
        UniqueConstraint(
            "facility_id",
            "space_code",
            name="uq_space_facility_code",
        ),
        CheckConstraint(
            "capacity > 0",
            name="ck_space_positive_capacity",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    facility_id: Mapped[int] = mapped_column(
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    space_code: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    space_name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    space_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    floor: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    capacity: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="ACTIVE"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    facility = relationship(
        "Facility", back_populates="spaces"
    )

    readings = relationship(
        "OccupancyReading",
        back_populates="space",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    alerts = relationship(
        "OccupancyAlert",
        back_populates="space",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )