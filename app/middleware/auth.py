"""
Authentication Middleware.

認証・認可機能を提供するミドルウェアとDependency。
"""

from typing import Optional
from uuid import UUID

from fastapi import Cookie, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import ForbiddenError, UnauthorizedError
from app.middleware.session import SessionManager, get_session_manager
from app.models.user import User
from app.repositories.user_repository import UserRepository

SESSION_COOKIE_NAME = "session_id"


async def get_session_id(
    session_id: Optional[str] = Cookie(None, alias=SESSION_COOKIE_NAME),
) -> Optional[str]:
    """
    Get session ID from cookie.

    Args:
        session_id: Session ID from cookie.

    Returns:
        Session ID if present, None otherwise.
    """
    return session_id


async def get_current_user_id(
    session_id: Optional[str] = Depends(get_session_id),
    session_manager: SessionManager = Depends(get_session_manager),
) -> Optional[UUID]:
    """
    Get current user ID from session.

    Args:
        session_id: Session ID from cookie.
        session_manager: Session manager instance.

    Returns:
        User UUID if authenticated, None otherwise.
    """
    if not session_id:
        return None

    return await session_manager.get_user_id(session_id)


async def get_current_user_optional(
    user_id: Optional[UUID] = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """
    Get current user (optional).

    Returns None if not authenticated instead of raising exception.

    Args:
        user_id: User ID from session.
        db: Database session.

    Returns:
        User if authenticated, None otherwise.
    """
    if not user_id:
        return None

    user_repo = UserRepository(db)
    return await user_repo.get_by_id(user_id)


async def get_current_user(
    user: Optional[User] = Depends(get_current_user_optional),
) -> User:
    """
    Get current authenticated user.

    Args:
        user: User from optional dependency.

    Returns:
        Authenticated User.

    Raises:
        UnauthorizedError: If not authenticated.
    """
    if not user:
        raise UnauthorizedError()

    if not user.is_active:
        raise UnauthorizedError("このアカウントは無効化されています")

    return user


async def require_admin(
    user: User = Depends(get_current_user),
) -> User:
    """
    Require admin role.

    Args:
        user: Current authenticated user.

    Returns:
        User with admin role.

    Raises:
        ForbiddenError: If user is not admin.
    """
    if not user.is_admin:
        raise ForbiddenError("管理者権限が必要です")

    return user


def require_role(allowed_roles: list[str]):
    """
    Create dependency that requires specific roles.

    Args:
        allowed_roles: List of allowed role names.

    Returns:
        Dependency function.

    Example:
        ```python
        @router.get("/admin")
        async def admin_only(user: User = Depends(require_role(["admin"]))):
            return {"message": "Admin area"}
        ```
    """

    async def role_checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise ForbiddenError(
                f"この操作には {', '.join(allowed_roles)} 権限が必要です"
            )
        return user

    return role_checker


async def get_csrf_token(
    request: Request,
    session_id: Optional[str] = Depends(get_session_id),
    session_manager: SessionManager = Depends(get_session_manager),
) -> Optional[str]:
    """
    Get CSRF token from session.

    Args:
        request: FastAPI request.
        session_id: Session ID from cookie.
        session_manager: Session manager instance.

    Returns:
        CSRF token if session exists, None otherwise.
    """
    if not session_id:
        return None

    return await session_manager.get_csrf_token(session_id)
