"""User model for authentication and authorization."""

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.document import Document
    from app.models.extraction import Extraction


class UserRole(str, enum.Enum):
    """User roles for RBAC."""

    ADMIN = "admin"
    FINANCE = "finance"
    MANAGER = "manager"
    ANALYST = "analyst"
    REVIEWER = "reviewer"


class User(Base, TimestampMixin):
    """User model for authentication."""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole),
        default=UserRole.ANALYST,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Cost center assignment (optional)
    cost_center_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )

    # Relationships
    documents: Mapped[list["Document"]] = relationship(
        "Document",
        back_populates="uploaded_by_user",
        lazy="selectin",
    )
    reviewed_extractions: Mapped[list["Extraction"]] = relationship(
        "Extraction",
        back_populates="reviewer",
        lazy="selectin",
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        "AuditLog",
        back_populates="user",
        lazy="selectin",
    )

    def has_role(self, *roles: UserRole) -> bool:
        """Check if user has any of the specified roles."""
        return self.role in roles

    def can_approve_expenses(self) -> bool:
        """Check if user can approve expenses."""
        return self.role in (UserRole.ADMIN, UserRole.FINANCE)

    def can_view_dashboard(self) -> bool:
        """Check if user can view dashboard."""
        return self.role in (
            UserRole.ADMIN,
            UserRole.FINANCE,
            UserRole.MANAGER,
            UserRole.ANALYST,
        )

    def can_manage_users(self) -> bool:
        """Check if user can manage other users."""
        return self.role == UserRole.ADMIN
