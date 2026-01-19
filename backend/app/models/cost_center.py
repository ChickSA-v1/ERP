"""Cost center model for expense allocation."""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.expense import Expense


class CostCenter(Base, TimestampMixin):
    """Cost center for expense allocation and reporting."""

    __tablename__ = "cost_centers"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Budget information (optional)
    monthly_budget: Mapped[float | None] = mapped_column(nullable=True)
    annual_budget: Mapped[float | None] = mapped_column(nullable=True)

    # Relationships
    expenses: Mapped[list["Expense"]] = relationship(
        "Expense",
        back_populates="cost_center",
        lazy="selectin",
    )

    @property
    def expense_count(self) -> int:
        """Get number of expenses for this cost center."""
        return len(self.expenses)

    @property
    def total_spend(self) -> float:
        """Get total spend for this cost center."""
        return sum(e.amount for e in self.expenses if not e.is_deleted)
