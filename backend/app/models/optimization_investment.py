from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Integer, String, Text, Numeric, Date,
    DateTime, ForeignKey, CheckConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class OptimizationInvestment(Base):
    __tablename__ = "optimization_investments"

    __table_args__ = (
        CheckConstraint(
            "investment_amount >= 0",
            name="ck_optimization_investment_amount"
        ),
        CheckConstraint(
            "expected_monthly_savings >= 0",
            name="ck_optimization_expected_savings"
        ),
        CheckConstraint(
            "evaluation_months > 0",
            name="ck_optimization_evaluation_months"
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

    recommendation_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "cost_recommendations.id",
            ondelete="SET NULL"
        ),
        nullable=True,
        index=True
    )

    investment_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    category: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    investment_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    expected_monthly_savings: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    actual_savings: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )

    evaluation_months: Mapped[int] = mapped_column(
        Integer, default=12, nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3), default="INR", nullable=False
    )

    investment_date: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20), default="PLANNED", nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    facility = relationship(
        "Facility", back_populates="optimization_investments"
    )

    recommendation = relationship(
        "CostRecommendation", back_populates="investments"
    )