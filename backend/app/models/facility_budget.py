from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Integer, String, Numeric, DateTime,
    ForeignKey, UniqueConstraint, CheckConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class FacilityBudget(Base):
    __tablename__ = "facility_budgets"

    __table_args__ = (
        UniqueConstraint(
            "facility_id", "category", "year", "month",
            name="uq_facility_monthly_budget"
        ),
        CheckConstraint(
            "month BETWEEN 1 AND 12",
            name="ck_budget_month"
        ),
        CheckConstraint(
            "budget_amount >= 0",
            name="ck_budget_amount"
        ),
        CheckConstraint(
            "warning_threshold > 0 AND warning_threshold <= 100",
            name="ck_budget_warning_threshold"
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

    category: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )

    year: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    month: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    budget_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3), default="INR", nullable=False
    )

    warning_threshold: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("80.00"),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20), default="ACTIVE", nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    facility = relationship(
        "Facility", back_populates="budgets"
    )