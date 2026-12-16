from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Integer, String, Numeric, Date, DateTime,
    ForeignKey, CheckConstraint, Text, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class VendorContract(Base):
    __tablename__ = "vendor_contracts"

    __table_args__ = (
        CheckConstraint(
            "contract_value >= 0 AND monthly_cost >= 0",
            name="ck_vendor_contract_cost"
        ),
        CheckConstraint(
            "end_date >= start_date",
            name="ck_vendor_contract_dates"
        ),
        CheckConstraint(
            "sla_compliance BETWEEN 0 AND 100",
            name="ck_vendor_sla_compliance"
        ),
        CheckConstraint(
            "utilization_percent BETWEEN 0 AND 100",
            name="ck_vendor_utilization"
        ),
        CheckConstraint(
            "performance_rating BETWEEN 0 AND 5",
            name="ck_vendor_performance_rating"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    vendor_id: Mapped[int] = mapped_column(
        ForeignKey("vendors.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    facility_id: Mapped[int] = mapped_column(
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    contract_code: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )

    service_type: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    contract_value: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    monthly_cost: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3), default="INR", nullable=False
    )

    start_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    end_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    sla_compliance: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    utilization_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    performance_rating: Mapped[Decimal] = mapped_column(
        Numeric(3, 2), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20), default="ACTIVE", nullable=False
    )

    notes: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    vendor = relationship(
        "Vendor", back_populates="contracts"
    )

    facility = relationship(
        "Facility", back_populates="vendor_contracts"
    )