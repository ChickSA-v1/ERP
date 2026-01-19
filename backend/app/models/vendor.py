"""Vendor model for expense vendors/merchants."""

from typing import TYPE_CHECKING

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.expense import Expense


class Vendor(Base, TimestampMixin):
    """Vendor/merchant for expenses."""

    __tablename__ = "vendors"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )  # Lowercase, stripped for matching

    # Optional metadata
    tax_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    category_default: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )  # Default category for this vendor

    # Relationships
    expenses: Mapped[list["Expense"]] = relationship(
        "Expense",
        back_populates="vendor",
        lazy="selectin",
    )

    @property
    def expense_count(self) -> int:
        """Get number of expenses from this vendor."""
        return len(self.expenses)

    @property
    def total_spend(self) -> float:
        """Get total spend with this vendor."""
        return sum(e.amount for e in self.expenses if not e.is_deleted)

    @classmethod
    def normalize_name(cls, name: str) -> str:
        """Normalize vendor name for matching."""
        return name.lower().strip()
