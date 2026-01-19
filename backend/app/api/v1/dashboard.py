"""Dashboard and analytics endpoints."""

from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DBSession, RequireAnalyst
from app.models.expense import Expense, ExpenseStatus
from app.models.extraction import Extraction, ExtractionStatus

router = APIRouter()


@router.get("/summary")
async def get_dashboard_summary(
    db: DBSession,
    current_user: RequireAnalyst,
) -> dict:
    """Get dashboard summary KPIs."""
    today = date.today()
    start_of_month = today.replace(day=1)
    start_of_last_month = (start_of_month - timedelta(days=1)).replace(day=1)
    end_of_last_month = start_of_month - timedelta(days=1)

    # MTD spend
    mtd_result = await db.execute(
        select(func.sum(Expense.amount)).where(
            Expense.expense_date >= start_of_month,
            Expense.deleted_at.is_(None),
            Expense.status == ExpenseStatus.APPROVED,
        )
    )
    mtd_spend = mtd_result.scalar() or 0

    # Last month spend
    last_month_result = await db.execute(
        select(func.sum(Expense.amount)).where(
            Expense.expense_date >= start_of_last_month,
            Expense.expense_date <= end_of_last_month,
            Expense.deleted_at.is_(None),
            Expense.status == ExpenseStatus.APPROVED,
        )
    )
    last_month_spend = last_month_result.scalar() or 0

    # Pending review count
    pending_result = await db.execute(
        select(func.count(Extraction.id)).where(
            Extraction.status == ExtractionStatus.NEEDS_REVIEW
        )
    )
    pending_review = pending_result.scalar() or 0

    # Total approved expenses count
    total_result = await db.execute(
        select(func.count(Expense.id)).where(
            Expense.deleted_at.is_(None),
            Expense.status == ExpenseStatus.APPROVED,
        )
    )
    total_expenses = total_result.scalar() or 0

    # Calculate change percentage
    if last_month_spend > 0:
        change_pct = ((mtd_spend - last_month_spend) / last_month_spend) * 100
    else:
        change_pct = 0

    return {
        "success": True,
        "data": {
            "mtd_spend": round(mtd_spend, 2),
            "last_month_spend": round(last_month_spend, 2),
            "change_percentage": round(change_pct, 1),
            "pending_review": pending_review,
            "total_expenses": total_expenses,
            "currency": "SAR",
        },
    }


@router.get("/spend-over-time")
async def get_spend_over_time(
    db: DBSession,
    current_user: RequireAnalyst,
    period: Annotated[str, Query(description="week or month")] = "month",
    months: Annotated[int, Query(description="Number of months to include")] = 6,
) -> dict:
    """Get spend over time for charts."""
    today = date.today()
    start_date = today - timedelta(days=months * 30)

    # Get expenses grouped by date
    result = await db.execute(
        select(Expense.expense_date, func.sum(Expense.amount))
        .where(
            Expense.expense_date >= start_date,
            Expense.deleted_at.is_(None),
            Expense.status == ExpenseStatus.APPROVED,
        )
        .group_by(Expense.expense_date)
        .order_by(Expense.expense_date)
    )
    daily_data = result.all()

    # Aggregate by period
    if period == "week":
        aggregated = {}
        for expense_date, amount in daily_data:
            # Get week start (Monday)
            week_start = expense_date - timedelta(days=expense_date.weekday())
            key = week_start.isoformat()
            aggregated[key] = aggregated.get(key, 0) + float(amount)

        data = [
            {"date": k, "amount": round(v, 2)} for k, v in sorted(aggregated.items())
        ]
    else:  # month
        aggregated = {}
        for expense_date, amount in daily_data:
            key = expense_date.strftime("%Y-%m")
            aggregated[key] = aggregated.get(key, 0) + float(amount)

        data = [
            {"date": k, "amount": round(v, 2)} for k, v in sorted(aggregated.items())
        ]

    return {
        "success": True,
        "data": data,
        "meta": {"period": period, "months": months},
    }


@router.get("/category-breakdown")
async def get_category_breakdown(
    db: DBSession,
    current_user: RequireAnalyst,
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
) -> dict:
    """Get expense breakdown by category."""
    from app.models.category import Category

    query = (
        select(Category.name, func.sum(Expense.amount))
        .join(Expense, Expense.category_id == Category.id)
        .where(
            Expense.deleted_at.is_(None),
            Expense.status == ExpenseStatus.APPROVED,
        )
        .group_by(Category.name)
    )

    if start_date:
        query = query.where(Expense.expense_date >= start_date)
    if end_date:
        query = query.where(Expense.expense_date <= end_date)

    result = await db.execute(query)
    breakdown = result.all()

    total = sum(float(amount) for _, amount in breakdown)

    data = [
        {
            "category": name,
            "amount": round(float(amount), 2),
            "percentage": round((float(amount) / total) * 100, 1) if total > 0 else 0,
        }
        for name, amount in breakdown
    ]

    # Sort by amount descending
    data.sort(key=lambda x: x["amount"], reverse=True)

    return {
        "success": True,
        "data": data,
        "meta": {"total": round(total, 2)},
    }


@router.get("/top-vendors")
async def get_top_vendors(
    db: DBSession,
    current_user: RequireAnalyst,
    limit: int = 10,
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
) -> dict:
    """Get top vendors by spend."""
    from app.models.vendor import Vendor

    query = (
        select(Vendor.name, func.sum(Expense.amount), func.count(Expense.id))
        .join(Expense, Expense.vendor_id == Vendor.id)
        .where(
            Expense.deleted_at.is_(None),
            Expense.status == ExpenseStatus.APPROVED,
        )
        .group_by(Vendor.name)
        .order_by(func.sum(Expense.amount).desc())
        .limit(limit)
    )

    if start_date:
        query = query.where(Expense.expense_date >= start_date)
    if end_date:
        query = query.where(Expense.expense_date <= end_date)

    result = await db.execute(query)
    vendors = result.all()

    return {
        "success": True,
        "data": [
            {
                "vendor": name,
                "total_spend": round(float(amount), 2),
                "transaction_count": count,
            }
            for name, amount, count in vendors
        ],
    }


@router.get("/forecast")
async def get_forecast(
    db: DBSession,
    current_user: RequireAnalyst,
    weeks: Annotated[int, Query(description="Weeks to forecast")] = 8,
) -> dict:
    """Get simple expense forecast."""
    # Get historical weekly spend for last 12 weeks
    today = date.today()
    start_date = today - timedelta(weeks=12)

    result = await db.execute(
        select(Expense.expense_date, func.sum(Expense.amount))
        .where(
            Expense.expense_date >= start_date,
            Expense.deleted_at.is_(None),
            Expense.status == ExpenseStatus.APPROVED,
        )
        .group_by(Expense.expense_date)
    )
    daily_data = result.all()

    # Aggregate to weekly
    weekly_spend = {}
    for expense_date, amount in daily_data:
        week_num = expense_date.isocalendar()[1]
        year = expense_date.year
        key = f"{year}-W{week_num:02d}"
        weekly_spend[key] = weekly_spend.get(key, 0) + float(amount)

    historical = list(weekly_spend.values())

    if len(historical) < 4:
        # Not enough data for forecasting
        return {
            "success": True,
            "data": {
                "message": "Not enough historical data for forecasting",
                "historical": [],
                "forecast": [],
            },
        }

    # Simple linear regression forecast
    import statistics

    avg_weekly = statistics.mean(historical)
    std_weekly = statistics.stdev(historical) if len(historical) > 1 else 0

    # Generate forecast
    forecast_data = []
    for i in range(weeks):
        forecast_date = today + timedelta(weeks=i + 1)
        week_start = forecast_date - timedelta(days=forecast_date.weekday())

        forecast_data.append({
            "week_start": week_start.isoformat(),
            "base": round(avg_weekly, 2),
            "conservative": round(avg_weekly * 1.1, 2),  # 10% buffer
            "aggressive": round(avg_weekly * 0.9, 2),  # 10% reduction
            "confidence_low": round(max(0, avg_weekly - std_weekly), 2),
            "confidence_high": round(avg_weekly + std_weekly, 2),
        })

    # Calculate burn rate and runway (if we had cash balance)
    monthly_burn = avg_weekly * 4.33  # Approximate weeks per month

    return {
        "success": True,
        "data": {
            "historical": [
                {"week": k, "amount": round(v, 2)}
                for k, v in sorted(weekly_spend.items())
            ],
            "forecast": forecast_data,
            "metrics": {
                "avg_weekly_spend": round(avg_weekly, 2),
                "monthly_burn_rate": round(monthly_burn, 2),
                "currency": "SAR",
            },
        },
    }


@router.get("/alerts")
async def get_alerts(
    db: DBSession,
    current_user: RequireAnalyst,
) -> dict:
    """Get active alerts."""
    alerts = []

    # Alert 1: High pending review count
    pending_result = await db.execute(
        select(func.count(Extraction.id)).where(
            Extraction.status == ExtractionStatus.NEEDS_REVIEW
        )
    )
    pending_count = pending_result.scalar() or 0

    if pending_count > 10:
        alerts.append({
            "type": "warning",
            "title": "High Review Queue",
            "message": f"{pending_count} extractions pending review",
            "action": "Review now",
            "action_url": "/review",
        })

    # Alert 2: Potential duplicates
    duplicate_result = await db.execute(
        select(func.count(Extraction.id)).where(
            Extraction.is_potential_duplicate == True,  # noqa: E712
            Extraction.status == ExtractionStatus.NEEDS_REVIEW,
        )
    )
    duplicate_count = duplicate_result.scalar() or 0

    if duplicate_count > 0:
        alerts.append({
            "type": "info",
            "title": "Potential Duplicates",
            "message": f"{duplicate_count} potential duplicate expenses detected",
            "action": "Review duplicates",
            "action_url": "/review?duplicates=true",
        })

    # Alert 3: Recent spend spike (MTD vs last month daily average)
    today = date.today()
    start_of_month = today.replace(day=1)
    days_in_month = (today - start_of_month).days + 1

    mtd_result = await db.execute(
        select(func.sum(Expense.amount)).where(
            Expense.expense_date >= start_of_month,
            Expense.deleted_at.is_(None),
            Expense.status == ExpenseStatus.APPROVED,
        )
    )
    mtd_spend = mtd_result.scalar() or 0

    if mtd_spend > 0 and days_in_month > 5:
        daily_avg_this_month = mtd_spend / days_in_month

        # Get last month's daily average
        start_of_last_month = (start_of_month - timedelta(days=1)).replace(day=1)
        end_of_last_month = start_of_month - timedelta(days=1)
        days_last_month = (end_of_last_month - start_of_last_month).days + 1

        last_month_result = await db.execute(
            select(func.sum(Expense.amount)).where(
                Expense.expense_date >= start_of_last_month,
                Expense.expense_date <= end_of_last_month,
                Expense.deleted_at.is_(None),
                Expense.status == ExpenseStatus.APPROVED,
            )
        )
        last_month_spend = last_month_result.scalar() or 0

        if last_month_spend > 0:
            daily_avg_last_month = last_month_spend / days_last_month
            spike_pct = ((daily_avg_this_month - daily_avg_last_month) / daily_avg_last_month) * 100

            if spike_pct > 50:
                alerts.append({
                    "type": "alert",
                    "title": "Spending Spike Detected",
                    "message": f"Daily spend is {spike_pct:.0f}% higher than last month",
                    "action": "View details",
                    "action_url": "/expenses",
                })

    return {
        "success": True,
        "data": alerts,
    }
