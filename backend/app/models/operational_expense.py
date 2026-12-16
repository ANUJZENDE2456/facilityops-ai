from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Integer, String, Date, DateTime, Numeric,
    ForeignKey, Text, CheckConstraint, Index, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class OperationalExpense(Base):
    __tablename__ = "operational_expenses"

    __table_args__ = (
        CheckConstraint(
            "amount >= 0",
            name="ck_operational_expense_amount"
        ),
        Index(
            "ix_expenses_facility_date",
            "facility_id",
            "expense_date"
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

    vendor_id: Mapped[int | None] = mapped_column(
        ForeignKey("vendors.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    category: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )

    subcategory: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    description: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3), default="INR", nullable=False
    )

    expense_date: Mapped[date] = mapped_column(
        Date, nullable=False, index=True
    )

    payment_status: Mapped[str] = mapped_column(
        String(20), default="PAID", nullable=False
    )

    source: Mapped[str] = mapped_column(
        String(50), default="SYNTHETIC", nullable=False
    )

    reference_number: Mapped[str | None] = mapped_column(
        String(100), unique=True, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    facility = relationship(
        "Facility", back_populates="operational_expenses"
    )

    vendor = relationship(
        "Vendor", back_populates="expenses"
    )