"""Audit log model for tracking all changes."""

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class AuditLog(Base, TimestampMixin):
    """Audit log for tracking all data changes."""

    __tablename__ = "audit_logs"

    # User who performed the action
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        index=True,
    )

    # Action details
    action: Mapped[str] = mapped_column(String(50), index=True)  # create, update, delete, approve, etc.
    resource_type: Mapped[str] = mapped_column(String(50), index=True)  # expense, document, etc.
    resource_id: Mapped[str] = mapped_column(String(50), index=True)

    # Change details
    changes: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    # Format: {"field": {"old": value, "new": value}}

    # Request context
    ip_address: Mapped[str | None] = mapped_column(String(50), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Additional context
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="audit_logs")

    @classmethod
    def log_create(
        cls,
        user_id: uuid.UUID,
        resource_type: str,
        resource_id: str,
        data: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> "AuditLog":
        """Create audit log for resource creation."""
        return cls(
            user_id=user_id,
            action="create",
            resource_type=resource_type,
            resource_id=resource_id,
            changes={"created": data} if data else None,
            ip_address=ip_address,
        )

    @classmethod
    def log_update(
        cls,
        user_id: uuid.UUID,
        resource_type: str,
        resource_id: str,
        old_data: dict[str, Any],
        new_data: dict[str, Any],
        ip_address: str | None = None,
    ) -> "AuditLog":
        """Create audit log for resource update."""
        changes = {}
        for key in set(old_data.keys()) | set(new_data.keys()):
            old_val = old_data.get(key)
            new_val = new_data.get(key)
            if old_val != new_val:
                changes[key] = {"old": old_val, "new": new_val}

        return cls(
            user_id=user_id,
            action="update",
            resource_type=resource_type,
            resource_id=resource_id,
            changes=changes if changes else None,
            ip_address=ip_address,
        )

    @classmethod
    def log_delete(
        cls,
        user_id: uuid.UUID,
        resource_type: str,
        resource_id: str,
        ip_address: str | None = None,
    ) -> "AuditLog":
        """Create audit log for resource deletion."""
        return cls(
            user_id=user_id,
            action="delete",
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
        )

    @classmethod
    def log_action(
        cls,
        user_id: uuid.UUID,
        action: str,
        resource_type: str,
        resource_id: str,
        notes: str | None = None,
        ip_address: str | None = None,
    ) -> "AuditLog":
        """Create audit log for custom action (approve, reject, etc.)."""
        return cls(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            notes=notes,
            ip_address=ip_address,
        )
