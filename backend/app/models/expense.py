"""Expense model for finalized expense records."""

import enum
import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, Enum, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.cost_center import CostCenter
    from app.models.extraction import Extraction
    from app.models.vendor import Vendor


class ExpenseStatus(str, enum.Enum):
    """Expense approval status."""

    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Expense(Base, TimestampMixin, SoftDeleteMixin):
    """Finalized expense record."""

    __tablename__ = "expenses"

    # Core expense data
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="SAR")
    expense_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    # VAT information
    vat_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    vat_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    amount_excluding_vat: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Description and metadata
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    invoice_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    payment_method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Status
    status: Mapped[ExpenseStatus] = mapped_column(
        Enum(ExpenseStatus),
        default=ExpenseStatus.PENDING,
        index=True,
    )

    # Foreign keys
    extraction_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("extractions.id"),
        nullable=True,
    )
    vendor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("vendors.id"),
        nullable=True,
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id"),
        nullable=True,
    )
    cost_center_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cost_centers.id"),
        nullable=True,
    )

    # Relationships
    extraction: Mapped["Extraction | None"] = relationship(
        "Extraction",
        back_populates="expense",
    )
    vendor: Mapped["Vendor | None"] = relationship(
        "Vendor",
        back_populates="expenses",
    )
    category: Mapped["Category | None"] = relationship(
        "Category",
        back_populates="expenses",
    )
    cost_center: Mapped["CostCenter | None"] = relationship(
        "CostCenter",
        back_populates="expenses",
    )

    @property
    def has_receipt(self) -> bool:
        """Check if expense has associated receipt/document."""
        return self.extraction_id is not None

    @property
    def net_amount(self) -> float:
        """Get amount excluding VAT."""
        if self.amount_excluding_vat is not None:
            return self.amount_excluding_vat
        if self.vat_amount is not None:
            return self.amount - self.vat_amount
        return self.amount
