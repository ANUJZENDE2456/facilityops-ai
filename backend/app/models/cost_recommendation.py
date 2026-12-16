from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Integer, String, Text, Numeric, DateTime,
    ForeignKey, CheckConstraint, UniqueConstraint,
    JSON, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class CostRecommendation(Base):
    __tablename__ = "cost_recommendations"

    __table_args__ = (
        UniqueConstraint(
            "facility_id", "recommendation_key",
            name="uq_facility_cost_recommendation"
        ),
        CheckConstraint(
            "estimated_monthly_savings >= 0",
            name="ck_recommendation_savings"
        ),
        CheckConstraint(
            "implementation_cost >= 0",
            name="ck_recommendation_implementation_cost"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    facility_id: Mapped[int] = mapped_column(
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    recommendation_key: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    category: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )

    title: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    priority: Mapped[str] = mapped_column(
        String(20), default="MEDIUM", nullable=False
    )

    estimated_monthly_savings: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"),
        nullable=False
    )

    implementation_cost: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"),
        nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3), default="INR", nullable=False
    )

    source_agent: Mapped[str] = mapped_column(
        String(50), default="COST", nullable=False
    )

    evidence: Mapped[dict | None] = mapped_column(
        JSON, nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20), default="PROPOSED",
        nullable=False, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    facility = relationship(
        "Facility", back_populates="cost_recommendations"
    )

    investments = relationship(
        "OptimizationInvestment",
        back_populates="recommendation",
        passive_deletes=True
    )