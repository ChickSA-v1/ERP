"""Category management endpoints."""

import uuid

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import CurrentUser, DBSession, RequireAdmin
from app.core.exceptions import NotFoundError, ValidationError
from app.models.category import Category

router = APIRouter()


class CategoryCreate(BaseModel):
    """Category creation schema."""

    name: str
    description: str | None = None
    parent_id: str | None = None
    icon: str | None = None
    color: str | None = None


class CategoryUpdate(BaseModel):
    """Category update schema."""

    name: str | None = None
    description: str | None = None
    icon: str | None = None
    color: str | None = None
    is_active: bool | None = None


class CategoryResponse(BaseModel):
    """Category response schema."""

    id: str
    name: str
    description: str | None
    icon: str | None
    color: str | None
    is_system: bool
    is_active: bool
    parent_id: str | None
    full_path: str


class CategoryListResponse(BaseModel):
    """Category list response."""

    success: bool = True
    data: list[CategoryResponse]


@router.get("", response_model=CategoryListResponse)
async def list_categories(
    db: DBSession,
    current_user: CurrentUser,
    active_only: bool = True,
) -> CategoryListResponse:
    """List all categories."""
    query = select(Category)

    if active_only:
        query = query.where(Category.is_active == True)  # noqa: E712

    query = query.order_by(Category.name)

    result = await db.execute(query)
    categories = result.scalars().all()

    return CategoryListResponse(
        data=[
            CategoryResponse(
                id=str(c.id),
                name=c.name,
                description=c.description,
                icon=c.icon,
                color=c.color,
                is_system=c.is_system,
                is_active=c.is_active,
                parent_id=str(c.parent_id) if c.parent_id else None,
                full_path=c.full_path,
            )
            for c in categories
        ]
    )


@router.post("", response_model=dict)
async def create_category(
    category_data: CategoryCreate,
    db: DBSession,
    current_user: RequireAdmin,
) -> dict:
    """Create a new category (admin only)."""
    # Validate parent if provided
    parent_id = None
    if category_data.parent_id:
        parent_result = await db.execute(
            select(Category).where(Category.id == uuid.UUID(category_data.parent_id))
        )
        parent = parent_result.scalar_one_or_none()
        if not parent:
            raise NotFoundError("Parent category", category_data.parent_id)
        parent_id = parent.id

    # Create category
    category = Category(
        name=category_data.name,
        description=category_data.description,
        parent_id=parent_id,
        icon=category_data.icon,
        color=category_data.color,
        is_system=False,
    )
    db.add(category)
    await db.commit()
    await db.refresh(category)

    return {
        "success": True,
        "data": {
            "id": str(category.id),
            "name": category.name,
            "full_path": category.full_path,
        },
    }


@router.get("/{category_id}", response_model=dict)
async def get_category(
    category_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> dict:
    """Get category details."""
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()

    if not category:
        raise NotFoundError("Category", str(category_id))

    return {
        "success": True,
        "data": {
            "id": str(category.id),
            "name": category.name,
            "description": category.description,
            "icon": category.icon,
            "color": category.color,
            "is_system": category.is_system,
            "is_active": category.is_active,
            "parent_id": str(category.parent_id) if category.parent_id else None,
            "full_path": category.full_path,
        },
    }


@router.put("/{category_id}", response_model=dict)
async def update_category(
    category_id: uuid.UUID,
    category_data: CategoryUpdate,
    db: DBSession,
    current_user: RequireAdmin,
) -> dict:
    """Update category (admin only)."""
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()

    if not category:
        raise NotFoundError("Category", str(category_id))

    if category.is_system:
        raise ValidationError("Cannot modify system category")

    # Update fields
    if category_data.name is not None:
        category.name = category_data.name
    if category_data.description is not None:
        category.description = category_data.description
    if category_data.icon is not None:
        category.icon = category_data.icon
    if category_data.color is not None:
        category.color = category_data.color
    if category_data.is_active is not None:
        category.is_active = category_data.is_active

    await db.commit()
    await db.refresh(category)

    return {"success": True, "message": "Category updated"}


@router.delete("/{category_id}", response_model=dict)
async def delete_category(
    category_id: uuid.UUID,
    db: DBSession,
    current_user: RequireAdmin,
) -> dict:
    """Deactivate category (admin only)."""
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()

    if not category:
        raise NotFoundError("Category", str(category_id))

    if category.is_system:
        raise ValidationError("Cannot delete system category")

    # Soft deactivate
    category.is_active = False
    await db.commit()

    return {"success": True, "message": "Category deactivated"}
