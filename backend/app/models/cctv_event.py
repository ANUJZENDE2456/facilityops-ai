from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    CheckConstraint,
    Index,
)
from sqlalchemy.orm import relationship

from app.database import Base


class CCTVEvent(Base):

    __tablename__ = "cctv_events"

    __table_args__ = (
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="ck_cctv_event_confidence",
        ),
        Index(
            "ix_cctv_events_facility_recorded_at",
            "facility_id",
            "recorded_at",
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

    space_id = Column(
        Integer,
        ForeignKey(
            "spaces.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    camera_code = Column(
        String(50),
        nullable=False,
        index=True,
    )

    location = Column(
        String(150),
        nullable=False,
    )

    event_type = Column(
        String(50),
        nullable=False,
        index=True,
    )

    confidence = Column(
        Float,
        nullable=False,
    )

    person_count = Column(
        Integer,
        nullable=False,
        default=0,
    )

    duration_seconds = Column(
        Integer,
        nullable=False,
        default=0,
    )

    is_suspicious = Column(
        Boolean,
        nullable=False,
        default=False,
    )

    severity = Column(
        String(20),
        nullable=False,
        default="LOW",
    )

    description = Column(
        Text,
        nullable=True,
    )

    recorded_at = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
        default=lambda: datetime.now(timezone.utc),
    )

    source = Column(
        String(30),
        nullable=False,
        default="SYNTHETIC",
    )

    facility = relationship(
        "Facility",
        back_populates="cctv_events",
    )

    space = relationship("Space")