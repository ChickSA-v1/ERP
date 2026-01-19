"""API dependencies for dependency injection."""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    AuthenticationError,
    InsufficientPermissionsError,
    UserNotFoundError,
)
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User, UserRole
from sqlalchemy import select


async def get_current_user(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    db: AsyncSession = Depends(get_db),
) -> User:
    """Get current authenticated user from JWT token."""
    if not authorization:
        raise AuthenticationError("Missing authorization header")

    # Extract token from "Bearer <token>"
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthenticationError("Invalid authorization header format")

    token = parts[1]

    # Decode and validate token
    payload = decode_token(token, expected_type="access")
    user_id = payload.get("sub")

    if not user_id:
        raise AuthenticationError("Invalid token payload")

    # Get user from database
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise UserNotFoundError(user_id)

    if not user.is_active:
        raise AuthenticationError("User account is deactivated")

    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Get current active user."""
    return current_user


def require_role(*required_roles: UserRole):
    """Dependency factory to require specific roles."""

    async def role_checker(
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if current_user.role not in required_roles:
            raise InsufficientPermissionsError(
                f"Required roles: {', '.join(r.value for r in required_roles)}"
            )
        return current_user

    return role_checker


# Common role dependencies
RequireAdmin = Annotated[User, Depends(require_role(UserRole.ADMIN))]
RequireFinance = Annotated[
    User, Depends(require_role(UserRole.ADMIN, UserRole.FINANCE))
]
RequireManager = Annotated[
    User, Depends(require_role(UserRole.ADMIN, UserRole.FINANCE, UserRole.MANAGER))
]
RequireReviewer = Annotated[
    User,
    Depends(
        require_role(
            UserRole.ADMIN, UserRole.FINANCE, UserRole.MANAGER, UserRole.REVIEWER
        )
    ),
]
RequireAnalyst = Annotated[
    User,
    Depends(
        require_role(
            UserRole.ADMIN, UserRole.FINANCE, UserRole.MANAGER, UserRole.ANALYST
        )
    ),
]


# Database session dependency
DBSession = Annotated[AsyncSession, Depends(get_db)]

# Current user dependency
CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_client_ip(request: Request) -> str | None:
    """Get client IP address from request."""
    # Check for forwarded IP (behind proxy)
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


ClientIP = Annotated[str | None, Depends(get_client_ip)]
