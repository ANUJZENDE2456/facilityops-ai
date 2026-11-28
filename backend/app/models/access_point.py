from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class AccessPoint(Base):

    __tablename__ = "access_points"

    __table_args__ = (
        UniqueConstraint(
            "facility_id",
            "access_point_code",
            name="uq_facility_access_point_code",
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    facility_id = Column(
        Integer,
        ForeignKey(
            "facilities.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    access_point_code = Column(
        String(50),
        nullable=False,
    )

    access_point_name = Column(
        String(150),
        nullable=False,
    )

    access_point_type = Column(
        String(50),
        nullable=False,
    )

    floor = Column(
        Integer,
        nullable=False,
        default=0,
    )

    is_restricted = Column(
        Boolean,
        nullable=False,
        default=False,
    )

    status = Column(
        String(30),
        nullable=False,
        default="ACTIVE",
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    facility = relationship(
        "Facility",
        back_populates="access_points",
    )

    access_events = relationship(
        "AccessEvent",
        back_populates="access_point",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )