"""Document model for uploaded files."""

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.extraction import Extraction
    from app.models.user import User


class DocumentStatus(str, enum.Enum):
    """Document processing status."""

    UPLOADED = "uploaded"
    PROCESSING = "processing"
    EXTRACTED = "extracted"
    FAILED = "failed"


class DocumentType(str, enum.Enum):
    """Type of document."""

    PDF = "pdf"
    EXCEL = "excel"
    IMAGE = "image"
    EMAIL = "email"


class Document(Base, TimestampMixin, SoftDeleteMixin):
    """Uploaded document model."""

    __tablename__ = "documents"

    # File information
    filename: Mapped[str] = mapped_column(String(255))  # UUID-based filename
    original_filename: Mapped[str] = mapped_column(String(500))  # Original name
    mime_type: Mapped[str] = mapped_column(String(100))
    file_size: Mapped[int] = mapped_column(BigInteger)  # Size in bytes
    storage_path: Mapped[str] = mapped_column(String(500))  # S3/MinIO path
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)  # SHA256

    # Processing information
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus),
        default=DocumentStatus.UPLOADED,
        index=True,
    )
    document_type: Mapped[DocumentType] = mapped_column(Enum(DocumentType))
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Source information (for email-sourced documents)
    source: Mapped[str] = mapped_column(String(50), default="upload")  # upload, email
    email_subject: Mapped[str | None] = mapped_column(String(500), nullable=True)
    email_from: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email_date: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Relationships
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
    )
    uploaded_by_user: Mapped["User"] = relationship(
        "User",
        back_populates="documents",
    )
    extractions: Mapped[list["Extraction"]] = relationship(
        "Extraction",
        back_populates="document",
        lazy="selectin",
    )

    @property
    def file_size_mb(self) -> float:
        """Get file size in megabytes."""
        return round(self.file_size / (1024 * 1024), 2)

    @property
    def latest_extraction(self) -> "Extraction | None":
        """Get the most recent extraction for this document."""
        if not self.extractions:
            return None
        return max(self.extractions, key=lambda e: e.created_at)
