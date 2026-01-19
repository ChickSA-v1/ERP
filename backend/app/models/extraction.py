"""Extraction model for document data extraction results."""

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.document import Document
    from app.models.expense import Expense
    from app.models.user import User


class ExtractionStatus(str, enum.Enum):
    """Extraction processing status."""

    PENDING = "pending"
    PROCESSING = "processing"
    NEEDS_REVIEW = "needs_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class Extraction(Base, TimestampMixin):
    """Data extraction result from a document."""

    __tablename__ = "extractions"

    # Document reference
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.id"),
        index=True,
    )

    # Extraction metadata
    model_version: Mapped[str] = mapped_column(String(100))  # e.g., "ollama/llama3"
    status: Mapped[ExtractionStatus] = mapped_column(
        Enum(ExtractionStatus),
        default=ExtractionStatus.PENDING,
        index=True,
    )

    # Raw extraction data (full JSON from LLM)
    raw_extracted_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    # Confidence scores (0-1 for each field)
    confidence_scores: Mapped[dict[str, float]] = mapped_column(JSON, default=dict)
    overall_confidence: Mapped[float] = mapped_column(Float, default=0.0)

    # Extracted fields (editable by reviewers)
    vendor_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="SAR")
    expense_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    vat_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    vat_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    category_guess: Mapped[str | None] = mapped_column(String(100), nullable=True)
    payment_method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    invoice_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # OCR text (for reference)
    ocr_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Duplicate detection
    is_potential_duplicate: Mapped[bool] = mapped_column(default=False)
    duplicate_of_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )

    # Review information
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    document: Mapped["Document"] = relationship(
        "Document",
        back_populates="extractions",
    )
    reviewer: Mapped["User | None"] = relationship(
        "User",
        back_populates="reviewed_extractions",
    )
    expense: Mapped["Expense | None"] = relationship(
        "Expense",
        back_populates="extraction",
        uselist=False,
    )

    @property
    def needs_review(self) -> bool:
        """Check if extraction needs manual review."""
        return (
            self.status == ExtractionStatus.NEEDS_REVIEW
            or self.overall_confidence < 0.7
            or self.is_potential_duplicate
        )

    def get_low_confidence_fields(self, threshold: float = 0.7) -> list[str]:
        """Get list of fields with confidence below threshold."""
        return [
            field
            for field, score in self.confidence_scores.items()
            if score < threshold
        ]
