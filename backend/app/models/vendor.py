from datetime import datetime

from sqlalchemy import (
    Integer, String, DateTime, Text, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    vendor_code: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False
    )

    vendor_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    service_category: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )

    contact_email: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    contact_phone: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )

    description: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20), default="ACTIVE", nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    contracts = relationship(
        "VendorContract", back_populates="vendor"
    )

    expenses = relationship(
        "OperationalExpense", back_populates="vendor",
        passive_deletes=True
    )