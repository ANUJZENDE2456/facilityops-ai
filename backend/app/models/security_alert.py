from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class SecurityAlert(Base):

    __tablename__ = "security_alerts"

    __table_args__ = (
        UniqueConstraint(
            "facility_id",
            "event_key",
            name="uq_security_alert_event",
        ),
        Index(
            "ix_security_alerts_facility_status",
            "facility_id",
            "status",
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

    access_event_id = Column(
        Integer,
        ForeignKey(
            "access_events.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    cctv_event_id = Column(
        Integer,
        ForeignKey(
            "cctv_events.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    visitor_log_id = Column(
        Integer,
        ForeignKey(
            "visitor_logs.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    event_key = Column(
        String(200),
        nullable=False,
    )

    alert_type = Column(
        String(50),
        nullable=False,
        index=True,
    )

    severity = Column(
        String(20),
        nullable=False,
        index=True,
    )

    title = Column(
        String(200),
        nullable=False,
    )

    description = Column(
        Text,
        nullable=False,
    )

    location = Column(
        String(150),
        nullable=True,
    )

    person_code = Column(
        String(50),
        nullable=True,
    )

    detection_method = Column(
        String(30),
        nullable=False,
        default="RULE_BASED",
    )

    anomaly_score = Column(
        Float,
        nullable=True,
    )

    evidence = Column(
        JSON,
        nullable=True,
    )

    recommended_action = Column(
        Text,
        nullable=True,
    )

    status = Column(
        String(30),
        nullable=False,
        default="OPEN",
        index=True,
    )

    investigation_notes = Column(
        Text,
        nullable=True,
    )

    detected_at = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    resolved_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    facility = relationship(
        "Facility",
        back_populates="security_alerts",
    )

    access_event = relationship("AccessEvent")

    cctv_event = relationship("CCTVEvent")

    visitor_log = relationship("VisitorLog")