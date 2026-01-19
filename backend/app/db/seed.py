"""Database seeding script for initial data."""

import asyncio

from sqlalchemy import select

from app.core.logging import get_logger
from app.core.security import hash_password
from app.db.session import async_session_maker
from app.models.category import Category
from app.models.cost_center import CostCenter
from app.models.user import User, UserRole

logger = get_logger(__name__)


# Default categories
DEFAULT_CATEGORIES = [
    {"name": "Office Supplies", "icon": "folder", "color": "#3B82F6", "is_system": True},
    {"name": "Travel", "icon": "plane", "color": "#10B981", "is_system": True},
    {"name": "IT & Software", "icon": "laptop", "color": "#8B5CF6", "is_system": True},
    {"name": "Marketing", "icon": "megaphone", "color": "#F59E0B", "is_system": True},
    {"name": "Utilities", "icon": "zap", "color": "#EF4444", "is_system": True},
    {"name": "Professional Services", "icon": "briefcase", "color": "#6366F1", "is_system": True},
    {"name": "Equipment", "icon": "tool", "color": "#14B8A6", "is_system": True},
    {"name": "Rent & Facilities", "icon": "home", "color": "#F97316", "is_system": True},
    {"name": "Meals & Entertainment", "icon": "coffee", "color": "#EC4899", "is_system": True},
    {"name": "Insurance", "icon": "shield", "color": "#64748B", "is_system": True},
    {"name": "Payroll", "icon": "users", "color": "#22C55E", "is_system": True},
    {"name": "Miscellaneous", "icon": "more-horizontal", "color": "#94A3B8", "is_system": True},
]

# Default cost centers
DEFAULT_COST_CENTERS = [
    {"name": "General & Administrative", "code": "GA001"},
    {"name": "Research & Development", "code": "RD001"},
    {"name": "Sales & Marketing", "code": "SM001"},
    {"name": "Operations", "code": "OP001"},
    {"name": "Human Resources", "code": "HR001"},
    {"name": "Finance", "code": "FN001"},
]

# Default admin user
DEFAULT_ADMIN = {
    "email": "admin@dataweave.com",
    "password": "admin123",  # Change in production!
    "full_name": "System Admin",
    "role": UserRole.ADMIN,
}


async def seed_categories(db) -> None:
    """Seed default categories."""
    logger.info("seeding_categories")

    for cat_data in DEFAULT_CATEGORIES:
        # Check if exists
        result = await db.execute(
            select(Category).where(Category.name == cat_data["name"])
        )
        existing = result.scalar_one_or_none()

        if not existing:
            category = Category(**cat_data)
            db.add(category)
            logger.info("created_category", name=cat_data["name"])

    await db.commit()


async def seed_cost_centers(db) -> None:
    """Seed default cost centers."""
    logger.info("seeding_cost_centers")

    for cc_data in DEFAULT_COST_CENTERS:
        # Check if exists
        result = await db.execute(
            select(CostCenter).where(CostCenter.code == cc_data["code"])
        )
        existing = result.scalar_one_or_none()

        if not existing:
            cost_center = CostCenter(**cc_data)
            db.add(cost_center)
            logger.info("created_cost_center", code=cc_data["code"])

    await db.commit()


async def seed_admin_user(db) -> None:
    """Seed default admin user."""
    logger.info("seeding_admin_user")

    # Check if exists
    result = await db.execute(
        select(User).where(User.email == DEFAULT_ADMIN["email"])
    )
    existing = result.scalar_one_or_none()

    if not existing:
        user = User(
            email=DEFAULT_ADMIN["email"],
            hashed_password=hash_password(DEFAULT_ADMIN["password"]),
            full_name=DEFAULT_ADMIN["full_name"],
            role=DEFAULT_ADMIN["role"],
        )
        db.add(user)
        await db.commit()
        logger.info("created_admin_user", email=DEFAULT_ADMIN["email"])
    else:
        logger.info("admin_user_exists", email=DEFAULT_ADMIN["email"])


async def seed_all() -> None:
    """Run all seed functions."""
    logger.info("starting_database_seed")

    async with async_session_maker() as db:
        await seed_categories(db)
        await seed_cost_centers(db)
        await seed_admin_user(db)

    logger.info("database_seed_completed")


if __name__ == "__main__":
    asyncio.run(seed_all())
