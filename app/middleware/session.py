"""
Session Management Middleware.

Redisを使用したセッション管理機能を提供する。
"""

import json
import secrets
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

import redis.asyncio as redis

from app.config import settings
from app.constants import SESSION_CSRF_TOKEN_KEY, SESSION_USER_ID_KEY


class SessionManager:
    """
    Redis-based session manager.

    Handles session creation, retrieval, and deletion.
    """

    def __init__(self) -> None:
        """Initialize SessionManager with Redis connection."""
        self._redis: Optional[redis.Redis] = None

    async def get_redis(self) -> redis.Redis:
        """
        Get or create Redis connection.

        Returns:
            Redis connection instance.
        """
        if self._redis is None:
            self._redis = redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
            )
        return self._redis

    async def close(self) -> None:
        """Close Redis connection."""
        if self._redis:
            await self._redis.close()
            self._redis = None

    def _get_session_key(self, session_id: str) -> str:
        """
        Generate Redis key for session.

        Args:
            session_id: Session ID.

        Returns:
            Redis key string.
        """
        return f"session:{session_id}"

    async def create_session(self, user_id: UUID) -> str:
        """
        Create a new session for user.

        Args:
            user_id: User UUID.

        Returns:
            Session ID string.
        """
        redis_client = await self.get_redis()
        session_id = secrets.token_urlsafe(32)
        csrf_token = secrets.token_urlsafe(32)

        session_data = {
            SESSION_USER_ID_KEY: str(user_id),
            SESSION_CSRF_TOKEN_KEY: csrf_token,
            "created_at": datetime.utcnow().isoformat(),
        }

        await redis_client.setex(
            self._get_session_key(session_id),
            settings.SESSION_EXPIRE_SECONDS,
            json.dumps(session_data),
        )

        return session_id

    async def get_session(self, session_id: str) -> Optional[dict[str, Any]]:
        """
        Get session data by session ID.

        Args:
            session_id: Session ID.

        Returns:
            Session data dictionary if found, None otherwise.
        """
        redis_client = await self.get_redis()
        data = await redis_client.get(self._get_session_key(session_id))

        if data:
            return json.loads(data)
        return None

    async def get_user_id(self, session_id: str) -> Optional[UUID]:
        """
        Get user ID from session.

        Args:
            session_id: Session ID.

        Returns:
            User UUID if found, None otherwise.
        """
        session = await self.get_session(session_id)
        if session and SESSION_USER_ID_KEY in session:
            return UUID(session[SESSION_USER_ID_KEY])
        return None

    async def get_csrf_token(self, session_id: str) -> Optional[str]:
        """
        Get CSRF token from session.

        Args:
            session_id: Session ID.

        Returns:
            CSRF token if found, None otherwise.
        """
        session = await self.get_session(session_id)
        if session and SESSION_CSRF_TOKEN_KEY in session:
            return session[SESSION_CSRF_TOKEN_KEY]
        return None

    async def delete_session(self, session_id: str) -> bool:
        """
        Delete session.

        Args:
            session_id: Session ID.

        Returns:
            True if deleted, False otherwise.
        """
        redis_client = await self.get_redis()
        result = await redis_client.delete(self._get_session_key(session_id))
        return result > 0

    async def refresh_session(self, session_id: str) -> bool:
        """
        Refresh session expiration time.

        Args:
            session_id: Session ID.

        Returns:
            True if refreshed, False otherwise.
        """
        redis_client = await self.get_redis()
        return await redis_client.expire(
            self._get_session_key(session_id),
            settings.SESSION_EXPIRE_SECONDS,
        )

    async def update_session(
        self,
        session_id: str,
        key: str,
        value: Any,
    ) -> bool:
        """
        Update session data.

        Args:
            session_id: Session ID.
            key: Data key to update.
            value: New value.

        Returns:
            True if updated, False otherwise.
        """
        session = await self.get_session(session_id)
        if not session:
            return False

        session[key] = value

        redis_client = await self.get_redis()
        ttl = await redis_client.ttl(self._get_session_key(session_id))
        if ttl > 0:
            await redis_client.setex(
                self._get_session_key(session_id),
                ttl,
                json.dumps(session),
            )
            return True
        return False


# Global session manager instance
session_manager = SessionManager()


async def get_session_manager() -> SessionManager:
    """
    Dependency for getting session manager.

    Returns:
        SessionManager instance.
    """
    return session_manager
