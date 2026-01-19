"""Expense management endpoints."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import ClientIP, CurrentUser, DBSession, RequireFinance
from app.core.exceptions import ExpenseNotFoundError
from app.models.audit_log import AuditLog
from app.models.expense import Expense, ExpenseStatus

router = APIRouter()


class ExpenseUpdate(BaseModel):
    """Expense update schema."""

    amount: float | None = None
    currency: str | None = None
    expense_date: date | None = None
    vat_amount: float | None = None
    description: str | None = None
    category_id: str | None = None
    cost_center_id: str | None = None
    vendor_id: str | None = None
    notes: str | None = None


class ExpenseResponse(BaseModel):
    """Expense response schema."""

    id: str
    amount: float
    currency: str
    expense_date: str
    vat_amount: float | None
    description: str | None
    status: str
    vendor_name: str | None
    category_name: str | None
    cost_center_name: str | None
    has_receipt: bool
    created_at: str


class ExpenseListResponse(BaseModel):
    """Expense list response."""

    success: bool = True
    data: list[ExpenseResponse]
    meta: dict


@router.get("", response_model=ExpenseListResponse)
async def list_expenses(
    db: DBSession,
    current_user: CurrentUser,
    status: Annotated[str | None, Query(description="Filter by status")] = None,
    category_id: Annotated[str | None, Query(description="Filter by category")] = None,
    vendor_id: Annotated[str | None, Query(description="Filter by vendor")] = None,
    cost_center_id: Annotated[str | None, Query(description="Filter by cost center")] = None,
    start_date: Annotated[date | None, Query(description="Start date")] = None,
    end_date: Annotated[date | None, Query(description="End date")] = None,
    skip: int = 0,
    limit: int = 20,
) -> ExpenseListResponse:
    """List expenses with filters."""
    query = select(Expense).where(Expense.deleted_at.is_(None))

    # Apply filters
    if status:
        query = query.where(Expense.status == ExpenseStatus(status))
    if category_id:
        query = query.where(Expense.category_id == uuid.UUID(category_id))
    if vendor_id:
        query = query.where(Expense.vendor_id == uuid.UUID(vendor_id))
    if cost_center_id:
        query = query.where(Expense.cost_center_id == uuid.UUID(cost_center_id))
    if start_date:
        query = query.where(Expense.expense_date >= start_date)
    if end_date:
        query = query.where(Expense.expense_date <= end_date)

    query = query.order_by(Expense.expense_date.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    expenses = result.scalars().all()

    # Count total
    count_query = select(Expense).where(Expense.deleted_at.is_(None))
    if status:
        count_query = count_query.where(Expense.status == ExpenseStatus(status))
    count_result = await db.execute(count_query)
    total = len(count_result.scalars().all())

    return ExpenseListResponse(
        data=[
            ExpenseResponse(
                id=str(e.id),
                amount=e.amount,
                currency=e.currency,
                expense_date=e.expense_date.isoformat(),
                vat_amount=e.vat_amount,
                description=e.description,
                status=e.status.value,
                vendor_name=e.vendor.name if e.vendor else None,
                category_name=e.category.name if e.category else None,
                cost_center_name=e.cost_center.name if e.cost_center else None,
                has_receipt=e.has_receipt,
                created_at=e.created_at.isoformat(),
            )
            for e in expenses
        ],
        meta={"skip": skip, "limit": limit, "total": total},
    )


@router.get("/{expense_id}")
async def get_expense(
    expense_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> dict:
    """Get expense details."""
    result = await db.execute(
        select(Expense).where(
            Expense.id == expense_id, Expense.deleted_at.is_(None)
        )
    )
    expense = result.scalar_one_or_none()

    if not expense:
        raise ExpenseNotFoundError(str(expense_id))

    return {
        "success": True,
        "data": {
            "id": str(expense.id),
            "amount": expense.amount,
            "currency": expense.currency,
            "expense_date": expense.expense_date.isoformat(),
            "vat_amount": expense.vat_amount,
            "vat_rate": expense.vat_rate,
            "description": expense.description,
            "invoice_number": expense.invoice_number,
            "payment_method": expense.payment_method,
            "notes": expense.notes,
            "status": expense.status.value,
            "vendor": {
                "id": str(expense.vendor.id),
                "name": expense.vendor.name,
            }
            if expense.vendor
            else None,
            "category": {
                "id": str(expense.category.id),
                "name": expense.category.name,
            }
            if expense.category
            else None,
            "cost_center": {
                "id": str(expense.cost_center.id),
                "name": expense.cost_center.name,
                "code": expense.cost_center.code,
            }
            if expense.cost_center
            else None,
            "extraction_id": str(expense.extraction_id) if expense.extraction_id else None,
            "created_at": expense.created_at.isoformat(),
            "updated_at": expense.updated_at.isoformat(),
        },
    }


@router.put("/{expense_id}")
async def update_expense(
    expense_id: uuid.UUID,
    expense_data: ExpenseUpdate,
    db: DBSession,
    current_user: CurrentUser,
    client_ip: ClientIP,
) -> dict:
    """Update expense details."""
    result = await db.execute(
        select(Expense).where(
            Expense.id == expense_id, Expense.deleted_at.is_(None)
        )
    )
    expense = result.scalar_one_or_none()

    if not expense:
        raise ExpenseNotFoundError(str(expense_id))

    # Track changes for audit
    old_data = expense.to_dict()

    # Update fields
    if expense_data.amount is not None:
        expense.amount = expense_data.amount
    if expense_data.currency is not None:
        expense.currency = expense_data.currency
    if expense_data.expense_date is not None:
        expense.expense_date = expense_data.expense_date
    if expense_data.vat_amount is not None:
        expense.vat_amount = expense_data.vat_amount
    if expense_data.description is not None:
        expense.description = expense_data.description
    if expense_data.notes is not None:
        expense.notes = expense_data.notes
    if expense_data.category_id is not None:
        expense.category_id = uuid.UUID(expense_data.category_id)
    if expense_data.cost_center_id is not None:
        expense.cost_center_id = uuid.UUID(expense_data.cost_center_id)
    if expense_data.vendor_id is not None:
        expense.vendor_id = uuid.UUID(expense_data.vendor_id)

    # Audit log
    new_data = expense.to_dict()
    audit_log = AuditLog.log_update(
        user_id=current_user.id,
        resource_type="expense",
        resource_id=str(expense_id),
        old_data=old_data,
        new_data=new_data,
        ip_address=client_ip,
    )
    db.add(audit_log)

    await db.commit()
    await db.refresh(expense)

    return {"success": True, "message": "Expense updated"}


@router.delete("/{expense_id}")
async def delete_expense(
    expense_id: uuid.UUID,
    db: DBSession,
    current_user: RequireFinance,
    client_ip: ClientIP,
) -> dict:
    """Soft delete an expense (finance role required)."""
    from datetime import datetime, timezone

    result = await db.execute(
        select(Expense).where(
            Expense.id == expense_id, Expense.deleted_at.is_(None)
        )
    )
    expense = result.scalar_one_or_none()

    if not expense:
        raise ExpenseNotFoundError(str(expense_id))

    expense.deleted_at = datetime.now(timezone.utc)

    # Audit log
    audit_log = AuditLog.log_delete(
        user_id=current_user.id,
        resource_type="expense",
        resource_id=str(expense_id),
        ip_address=client_ip,
    )
    db.add(audit_log)

    await db.commit()

    return {"success": True, "message": "Expense deleted"}


@router.get("/export/csv")
async def export_expenses_csv(
    db: DBSession,
    current_user: CurrentUser,
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
    category_id: Annotated[str | None, Query()] = None,
) -> dict:
    """Export expenses as CSV."""
    import csv
    import io

    query = select(Expense).where(Expense.deleted_at.is_(None))

    if start_date:
        query = query.where(Expense.expense_date >= start_date)
    if end_date:
        query = query.where(Expense.expense_date <= end_date)
    if category_id:
        query = query.where(Expense.category_id == uuid.UUID(category_id))

    query = query.order_by(Expense.expense_date.desc())

    result = await db.execute(query)
    expenses = result.scalars().all()

    # Generate CSV
    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        "Date",
        "Amount",
        "Currency",
        "VAT",
        "Vendor",
        "Category",
        "Cost Center",
        "Description",
        "Status",
    ])

    # Data rows
    for e in expenses:
        writer.writerow([
            e.expense_date.isoformat(),
            e.amount,
            e.currency,
            e.vat_amount or "",
            e.vendor.name if e.vendor else "",
            e.category.name if e.category else "",
            e.cost_center.name if e.cost_center else "",
            e.description or "",
            e.status.value,
        ])

    csv_content = output.getvalue()

    return {
        "success": True,
        "data": {
            "content": csv_content,
            "filename": f"expenses_{date.today().isoformat()}.csv",
            "mime_type": "text/csv",
        },
    }
