from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
)
from sqlalchemy.orm import relationship

from app.database import Base


class AccessEvent(Base):

    __tablename__ = "access_events"

    __table_args__ = (
        Index(
            "ix_access_events_point_recorded_at",
            "access_point_id",
            "recorded_at",
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    access_point_id = Column(
        Integer,
        ForeignKey(
            "access_points.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    person_code = Column(
        String(50),
        nullable=False,
        index=True,
    )

    person_type = Column(
        String(30),
        nullable=False,
    )

    access_method = Column(
        String(30),
        nullable=False,
    )

    direction = Column(
        String(20),
        nullable=False,
    )

    access_result = Column(
        String(30),
        nullable=False,
        index=True,
    )

    denial_reason = Column(
        String(150),
        nullable=True,
    )

    is_authorized = Column(
        Boolean,
        nullable=False,
        default=True,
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

    access_point = relationship(
        "AccessPoint",
        back_populates="access_events",
    )