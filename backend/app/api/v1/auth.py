"""Authentication endpoints."""

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DBSession
from app.core.exceptions import InvalidCredentialsError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.models.user import User

router = APIRouter()


class LoginRequest(BaseModel):
    """Login request schema."""

    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Token response schema."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """User response schema."""

    id: str
    email: str
    full_name: str
    role: str
    is_active: bool

    class Config:
        from_attributes = True


class AuthResponse(BaseModel):
    """Full auth response with user data."""

    success: bool = True
    data: dict


@router.post("/login", response_model=AuthResponse)
async def login(
    request: LoginRequest,
    db: DBSession,
) -> AuthResponse:
    """Authenticate user and return tokens."""
    # Find user by email
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(request.password, user.hashed_password):
        raise InvalidCredentialsError()

    if not user.is_active:
        raise InvalidCredentialsError()

    # Create tokens
    access_token = create_access_token(
        subject=str(user.id),
        extra_claims={"role": user.role.value},
    )
    refresh_token = create_refresh_token(subject=str(user.id))

    return AuthResponse(
        data={
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "role": user.role.value,
            },
        }
    )


class RefreshRequest(BaseModel):
    """Refresh token request."""

    refresh_token: str


@router.post("/refresh", response_model=AuthResponse)
async def refresh_token(
    request: RefreshRequest,
    db: DBSession,
) -> AuthResponse:
    """Refresh access token using refresh token."""
    # Decode refresh token
    payload = decode_token(request.refresh_token, expected_type="refresh")
    user_id = payload.get("sub")

    # Get user
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise InvalidCredentialsError()

    # Create new tokens
    access_token = create_access_token(
        subject=str(user.id),
        extra_claims={"role": user.role.value},
    )
    new_refresh_token = create_refresh_token(subject=str(user.id))

    return AuthResponse(
        data={
            "access_token": access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
        }
    )


@router.post("/logout")
async def logout(response: Response) -> dict:
    """Logout user (client should discard tokens)."""
    # In a stateless JWT system, logout is handled client-side
    # For added security, we could maintain a token blacklist in Redis
    return {"success": True, "message": "Logged out successfully"}


@router.get("/me", response_model=AuthResponse)
async def get_current_user_info(current_user: CurrentUser) -> AuthResponse:
    """Get current authenticated user info."""
    return AuthResponse(
        data={
            "user": {
                "id": str(current_user.id),
                "email": current_user.email,
                "full_name": current_user.full_name,
                "role": current_user.role.value,
                "is_active": current_user.is_active,
            }
        }
    )
