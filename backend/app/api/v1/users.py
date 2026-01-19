"""User management endpoints."""

from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, EmailStr
from sqlalchemy import select

from app.api.deps import DBSession, RequireAdmin
from app.core.exceptions import NotFoundError, ValidationError
from app.core.security import hash_password, validate_password_strength
from app.models.user import User, UserRole

router = APIRouter()


class UserCreate(BaseModel):
    """User creation schema."""

    email: EmailStr
    password: str
    full_name: str
    role: UserRole = UserRole.ANALYST


class UserUpdate(BaseModel):
    """User update schema."""

    full_name: str | None = None
    role: UserRole | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):
    """User response schema."""

    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: str

    class Config:
        from_attributes = True


class UsersListResponse(BaseModel):
    """Users list response."""

    success: bool = True
    data: list[UserResponse]
    meta: dict


@router.get("", response_model=UsersListResponse)
async def list_users(
    db: DBSession,
    current_user: RequireAdmin,
    skip: int = 0,
    limit: int = 20,
) -> UsersListResponse:
    """List all users (admin only)."""
    result = await db.execute(
        select(User).offset(skip).limit(limit).order_by(User.created_at.desc())
    )
    users = result.scalars().all()

    count_result = await db.execute(select(User))
    total = len(count_result.scalars().all())

    return UsersListResponse(
        data=[
            UserResponse(
                id=str(u.id),
                email=u.email,
                full_name=u.full_name,
                role=u.role.value,
                is_active=u.is_active,
                created_at=u.created_at.isoformat(),
            )
            for u in users
        ],
        meta={
            "skip": skip,
            "limit": limit,
            "total": total,
        },
    )


@router.post("", response_model=dict)
async def create_user(
    user_data: UserCreate,
    db: DBSession,
    current_user: RequireAdmin,
) -> dict:
    """Create a new user (admin only)."""
    # Check if email exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        raise ValidationError("User with this email already exists")

    # Validate password strength
    password_issues = validate_password_strength(user_data.password)
    if password_issues:
        raise ValidationError("Password does not meet requirements", details=password_issues)

    # Create user
    user = User(
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        full_name=user_data.full_name,
        role=user_data.role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return {
        "success": True,
        "data": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role.value,
        },
    }


@router.get("/{user_id}", response_model=dict)
async def get_user(
    user_id: UUID,
    db: DBSession,
    current_user: RequireAdmin,
) -> dict:
    """Get user by ID (admin only)."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise NotFoundError("User", str(user_id))

    return {
        "success": True,
        "data": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role.value,
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat(),
        },
    }


@router.put("/{user_id}", response_model=dict)
async def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    db: DBSession,
    current_user: RequireAdmin,
) -> dict:
    """Update user (admin only)."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise NotFoundError("User", str(user_id))

    # Update fields
    if user_data.full_name is not None:
        user.full_name = user_data.full_name
    if user_data.role is not None:
        user.role = user_data.role
    if user_data.is_active is not None:
        user.is_active = user_data.is_active

    await db.commit()
    await db.refresh(user)

    return {
        "success": True,
        "data": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role.value,
            "is_active": user.is_active,
        },
    }


@router.delete("/{user_id}", response_model=dict)
async def deactivate_user(
    user_id: UUID,
    db: DBSession,
    current_user: RequireAdmin,
) -> dict:
    """Deactivate user (admin only). Does not delete."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise NotFoundError("User", str(user_id))

    # Prevent self-deactivation
    if user.id == current_user.id:
        raise ValidationError("Cannot deactivate your own account")

    user.is_active = False
    await db.commit()

    return {"success": True, "message": "User deactivated"}
