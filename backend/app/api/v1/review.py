"""Review queue endpoints for extraction approval."""

import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import ClientIP, CurrentUser, DBSession, RequireReviewer
from app.core.exceptions import NotFoundError, ValidationError
from app.models.audit_log import AuditLog
from app.models.expense import Expense, ExpenseStatus
from app.models.extraction import Extraction, ExtractionStatus
from app.models.vendor import Vendor

router = APIRouter()


class ExtractionUpdate(BaseModel):
    """Extraction update schema for review."""

    vendor_name: str | None = None
    amount: float | None = None
    currency: str | None = None
    expense_date: str | None = None
    vat_amount: float | None = None
    vat_rate: float | None = None
    category_id: str | None = None
    cost_center_id: str | None = None
    description: str | None = None
    payment_method: str | None = None


class ReviewQueueResponse(BaseModel):
    """Review queue response."""

    success: bool = True
    data: list[dict]
    meta: dict


@router.get("/queue", response_model=ReviewQueueResponse)
async def get_review_queue(
    db: DBSession,
    current_user: RequireReviewer,
    skip: int = 0,
    limit: int = 20,
) -> ReviewQueueResponse:
    """Get extractions pending review."""
    query = (
        select(Extraction)
        .where(Extraction.status == ExtractionStatus.NEEDS_REVIEW)
        .order_by(Extraction.created_at.asc())
        .offset(skip)
        .limit(limit)
    )

    result = await db.execute(query)
    extractions = result.scalars().all()

    # Count total
    count_result = await db.execute(
        select(Extraction).where(Extraction.status == ExtractionStatus.NEEDS_REVIEW)
    )
    total = len(count_result.scalars().all())

    return ReviewQueueResponse(
        data=[
            {
                "id": str(e.id),
                "document_id": str(e.document_id),
                "document_filename": e.document.original_filename if e.document else None,
                "vendor_name": e.vendor_name,
                "amount": e.amount,
                "currency": e.currency,
                "expense_date": e.expense_date,
                "vat_amount": e.vat_amount,
                "category_guess": e.category_guess,
                "overall_confidence": e.overall_confidence,
                "confidence_scores": e.confidence_scores,
                "is_potential_duplicate": e.is_potential_duplicate,
                "low_confidence_fields": e.get_low_confidence_fields(),
                "created_at": e.created_at.isoformat(),
            }
            for e in extractions
        ],
        meta={"skip": skip, "limit": limit, "total": total},
    )


@router.get("/{extraction_id}")
async def get_extraction(
    extraction_id: uuid.UUID,
    db: DBSession,
    current_user: RequireReviewer,
) -> dict:
    """Get extraction details for review."""
    result = await db.execute(
        select(Extraction).where(Extraction.id == extraction_id)
    )
    extraction = result.scalar_one_or_none()

    if not extraction:
        raise NotFoundError("Extraction", str(extraction_id))

    return {
        "success": True,
        "data": {
            "id": str(extraction.id),
            "document_id": str(extraction.document_id),
            "document": {
                "id": str(extraction.document.id),
                "filename": extraction.document.original_filename,
                "mime_type": extraction.document.mime_type,
            }
            if extraction.document
            else None,
            "status": extraction.status.value,
            "model_version": extraction.model_version,
            "vendor_name": extraction.vendor_name,
            "amount": extraction.amount,
            "currency": extraction.currency,
            "expense_date": extraction.expense_date,
            "vat_amount": extraction.vat_amount,
            "vat_rate": extraction.vat_rate,
            "category_guess": extraction.category_guess,
            "payment_method": extraction.payment_method,
            "invoice_number": extraction.invoice_number,
            "description": extraction.description,
            "overall_confidence": extraction.overall_confidence,
            "confidence_scores": extraction.confidence_scores,
            "raw_extracted_json": extraction.raw_extracted_json,
            "ocr_text": extraction.ocr_text[:1000] if extraction.ocr_text else None,
            "is_potential_duplicate": extraction.is_potential_duplicate,
            "duplicate_of_id": str(extraction.duplicate_of_id)
            if extraction.duplicate_of_id
            else None,
            "created_at": extraction.created_at.isoformat(),
        },
    }


@router.put("/{extraction_id}")
async def update_extraction(
    extraction_id: uuid.UUID,
    update_data: ExtractionUpdate,
    db: DBSession,
    current_user: RequireReviewer,
    client_ip: ClientIP,
) -> dict:
    """Update extraction fields during review."""
    result = await db.execute(
        select(Extraction).where(Extraction.id == extraction_id)
    )
    extraction = result.scalar_one_or_none()

    if not extraction:
        raise NotFoundError("Extraction", str(extraction_id))

    if extraction.status == ExtractionStatus.APPROVED:
        raise ValidationError("Cannot modify approved extraction")

    # Update fields
    if update_data.vendor_name is not None:
        extraction.vendor_name = update_data.vendor_name
    if update_data.amount is not None:
        extraction.amount = update_data.amount
    if update_data.currency is not None:
        extraction.currency = update_data.currency
    if update_data.expense_date is not None:
        extraction.expense_date = update_data.expense_date
    if update_data.vat_amount is not None:
        extraction.vat_amount = update_data.vat_amount
    if update_data.vat_rate is not None:
        extraction.vat_rate = update_data.vat_rate
    if update_data.description is not None:
        extraction.description = update_data.description
    if update_data.payment_method is not None:
        extraction.payment_method = update_data.payment_method

    await db.commit()

    return {"success": True, "message": "Extraction updated"}


@router.post("/{extraction_id}/approve")
async def approve_extraction(
    extraction_id: uuid.UUID,
    db: DBSession,
    current_user: RequireReviewer,
    client_ip: ClientIP,
) -> dict:
    """Approve extraction and create expense record."""
    result = await db.execute(
        select(Extraction).where(Extraction.id == extraction_id)
    )
    extraction = result.scalar_one_or_none()

    if not extraction:
        raise NotFoundError("Extraction", str(extraction_id))

    if extraction.status == ExtractionStatus.APPROVED:
        raise ValidationError("Extraction already approved")

    # Validate required fields
    if not extraction.amount:
        raise ValidationError("Amount is required")
    if not extraction.expense_date:
        raise ValidationError("Date is required")

    # Get or create vendor
    vendor_id = None
    if extraction.vendor_name:
        normalized = Vendor.normalize_name(extraction.vendor_name)
        vendor_result = await db.execute(
            select(Vendor).where(Vendor.normalized_name == normalized)
        )
        vendor = vendor_result.scalar_one_or_none()

        if not vendor:
            vendor = Vendor(
                name=extraction.vendor_name,
                normalized_name=normalized,
            )
            db.add(vendor)
            await db.flush()

        vendor_id = vendor.id

    # Parse expense date
    try:
        expense_date = date.fromisoformat(extraction.expense_date)
    except ValueError:
        raise ValidationError("Invalid date format")

    # Create expense record
    expense = Expense(
        extraction_id=extraction.id,
        vendor_id=vendor_id,
        amount=extraction.amount,
        currency=extraction.currency,
        expense_date=expense_date,
        vat_amount=extraction.vat_amount,
        vat_rate=extraction.vat_rate,
        description=extraction.description,
        payment_method=extraction.payment_method,
        invoice_number=extraction.invoice_number,
        status=ExpenseStatus.APPROVED,
    )
    db.add(expense)

    # Update extraction status
    extraction.status = ExtractionStatus.APPROVED
    extraction.reviewed_by = current_user.id
    extraction.reviewed_at = datetime.now(timezone.utc)

    # Audit log
    audit_log = AuditLog.log_action(
        user_id=current_user.id,
        action="approve",
        resource_type="extraction",
        resource_id=str(extraction_id),
        notes=f"Created expense {expense.id}",
        ip_address=client_ip,
    )
    db.add(audit_log)

    await db.commit()
    await db.refresh(expense)

    return {
        "success": True,
        "message": "Extraction approved",
        "data": {"expense_id": str(expense.id)},
    }


@router.post("/{extraction_id}/reject")
async def reject_extraction(
    extraction_id: uuid.UUID,
    db: DBSession,
    current_user: RequireReviewer,
    client_ip: ClientIP,
    reason: str | None = None,
) -> dict:
    """Reject extraction."""
    result = await db.execute(
        select(Extraction).where(Extraction.id == extraction_id)
    )
    extraction = result.scalar_one_or_none()

    if not extraction:
        raise NotFoundError("Extraction", str(extraction_id))

    if extraction.status == ExtractionStatus.APPROVED:
        raise ValidationError("Cannot reject approved extraction")

    # Update extraction status
    extraction.status = ExtractionStatus.REJECTED
    extraction.reviewed_by = current_user.id
    extraction.reviewed_at = datetime.now(timezone.utc)
    extraction.review_notes = reason

    # Audit log
    audit_log = AuditLog.log_action(
        user_id=current_user.id,
        action="reject",
        resource_type="extraction",
        resource_id=str(extraction_id),
        notes=reason,
        ip_address=client_ip,
    )
    db.add(audit_log)

    await db.commit()

    return {"success": True, "message": "Extraction rejected"}
