"""
CSRF Protection Middleware.

CSRF（Cross-Site Request Forgery）対策機能を提供する。
"""

import secrets
from typing import Optional

from fastapi import Depends, Header, Request

from app.exceptions import CSRFError
from app.middleware.auth import get_csrf_token as get_session_csrf_token
from app.middleware.auth import get_session_id
from app.middleware.session import SessionManager, get_session_manager

CSRF_HEADER_NAME = "X-CSRF-Token"
CSRF_FORM_FIELD = "csrf_token"

# HTTP methods that require CSRF validation
CSRF_PROTECTED_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

# Paths that are exempt from CSRF validation
CSRF_EXEMPT_PATHS = {
    "/api/auth/login",
    "/api/auth/register",
    "/health",
}


async def validate_csrf_token(
    request: Request,
    csrf_header: Optional[str] = Header(None, alias=CSRF_HEADER_NAME),
    session_csrf: Optional[str] = Depends(get_session_csrf_token),
) -> bool:
    """
    Validate CSRF token.

    Checks CSRF token from header or form data against session token.

    Args:
        request: FastAPI request.
        csrf_header: CSRF token from header.
        session_csrf: CSRF token from session.

    Returns:
        True if validation passes.

    Raises:
        CSRFError: If CSRF validation fails.
    """
    # Skip validation for safe methods
    if request.method not in CSRF_PROTECTED_METHODS:
        return True

    # Skip validation for exempt paths
    if request.url.path in CSRF_EXEMPT_PATHS:
        return True

    # Skip if no session (user not logged in)
    if not session_csrf:
        return True

    # Get CSRF token from request
    request_csrf = csrf_header

    # If not in header, try form data
    if not request_csrf:
        try:
            form = await request.form()
            request_csrf = form.get(CSRF_FORM_FIELD)
        except Exception:
            pass

    # Validate token
    if not request_csrf:
        raise CSRFError("CSRFトークンが見つかりません")

    if not secrets.compare_digest(request_csrf, session_csrf):
        raise CSRFError("CSRFトークンが無効です")

    return True


async def get_new_csrf_token(
    session_id: Optional[str] = Depends(get_session_id),
    session_manager: SessionManager = Depends(get_session_manager),
) -> Optional[str]:
    """
    Get or generate CSRF token for current session.

    Args:
        session_id: Session ID from cookie.
        session_manager: Session manager instance.

    Returns:
        CSRF token if session exists, None otherwise.
    """
    if not session_id:
        return None

    return await session_manager.get_csrf_token(session_id)


class CSRFProtection:
    """
    CSRF protection utility class.

    Provides methods for CSRF token generation and validation.
    """

    @staticmethod
    def generate_token() -> str:
        """
        Generate a new CSRF token.

        Returns:
            Random URL-safe string.
        """
        return secrets.token_urlsafe(32)

    @staticmethod
    def validate(request_token: str, session_token: str) -> bool:
        """
        Validate CSRF token.

        Args:
            request_token: Token from request.
            session_token: Token from session.

        Returns:
            True if tokens match.
        """
        if not request_token or not session_token:
            return False
        return secrets.compare_digest(request_token, session_token)
