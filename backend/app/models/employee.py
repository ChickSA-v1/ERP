"""Employee model for HR module."""

import uuid
from datetime import date

from sqlalchemy import Boolean, Date, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Employee(Base, TimestampMixin):
    """Employee record for HR module."""

    __tablename__ = "employees"

    # Basic information
    employee_id: Mapped[str] = mapped_column(
        String(20), unique=True, index=True
    )  # Internal ID
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Employment information
    department: Mapped[str | None] = mapped_column(String(100), nullable=True)
    job_title: Mapped[str | None] = mapped_column(String(100), nullable=True)
    hire_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    termination_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    # Compensation (estimated/budgeted)
    salary_estimate: Mapped[float | None] = mapped_column(Float, nullable=True)
    salary_currency: Mapped[str] = mapped_column(String(3), default="SAR")

    # Cost center assignment
    cost_center_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cost_centers.id"),
        nullable=True,
    )

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    @property
    def is_current_employee(self) -> bool:
        """Check if employee is currently active."""
        return self.is_active and self.termination_date is None

    @property
    def annual_cost_estimate(self) -> float | None:
        """Estimate annual cost (salary * 12 + overhead)."""
        if self.salary_estimate is None:
            return None
        # Rough estimate: salary + 30% benefits/overhead
        return self.salary_estimate * 12 * 1.3
