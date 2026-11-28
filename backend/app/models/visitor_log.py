from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Index,
)
from sqlalchemy.orm import relationship

from app.database import Base


class VisitorLog(Base):

    __tablename__ = "visitor_logs"

    __table_args__ = (
        CheckConstraint(
            "check_out_at IS NULL OR check_out_at >= check_in_at",
            name="ck_visitor_checkout_after_checkin",
        ),
        Index(
            "ix_visitor_logs_facility_checkin",
            "facility_id",
            "check_in_at",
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

    visitor_code = Column(
        String(50),
        nullable=False,
        index=True,
    )

    visitor_type = Column(
        String(30),
        nullable=False,
        default="GUEST",
    )

    host_code = Column(
        String(50),
        nullable=True,
    )

    purpose = Column(
        String(150),
        nullable=False,
    )

    authorized_space_id = Column(
        Integer,
        ForeignKey(
            "spaces.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    check_in_at = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    expected_checkout_at = Column(
        DateTime(timezone=True),
        nullable=False,
    )

    check_out_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    pass_status = Column(
        String(30),
        nullable=False,
        default="ACTIVE",
    )

    visit_status = Column(
        String(30),
        nullable=False,
        default="CHECKED_IN",
        index=True,
    )

    source = Column(
        String(30),
        nullable=False,
        default="SYNTHETIC",
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    facility = relationship(
        "Facility",
        back_populates="visitor_logs",
    )

    authorized_space = relationship("Space")