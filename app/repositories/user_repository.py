"""
User Repository.

ユーザーデータへのアクセスを抽象化するリポジトリクラス。
"""

from datetime import datetime
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    """
    Repository for User data access.

    Provides methods for CRUD operations on User model.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize UserRepository.

        Args:
            db: Async database session.
        """
        self.db = db

    async def get_by_id(self, user_id: UUID) -> Optional[User]:
        """
        Get user by ID.

        Args:
            user_id: User UUID.

        Returns:
            User if found, None otherwise.
        """
        result = await self.db.execute(
            select(User).where(User.id == user_id, User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username.

        Args:
            username: Username string.

        Returns:
            User if found, None otherwise.
        """
        result = await self.db.execute(
            select(User).where(User.username == username, User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email.

        Args:
            email: Email address.

        Returns:
            User if found, None otherwise.
        """
        result = await self.db.execute(
            select(User).where(User.email == email, User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    async def get_by_username_or_email(self, identifier: str) -> Optional[User]:
        """
        Get user by username or email.

        Args:
            identifier: Username or email address.

        Returns:
            User if found, None otherwise.
        """
        result = await self.db.execute(
            select(User).where(
                or_(User.username == identifier, User.email == identifier),
                User.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        include_inactive: bool = False,
    ) -> Sequence[User]:
        """
        Get all users with pagination.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            include_inactive: Include inactive users.

        Returns:
            Sequence of User objects.
        """
        query = select(User).where(User.deleted_at.is_(None))
        if not include_inactive:
            query = query.where(User.is_active.is_(True))
        query = query.order_by(User.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def count(self, include_inactive: bool = False) -> int:
        """
        Count total users.

        Args:
            include_inactive: Include inactive users.

        Returns:
            Total user count.
        """
        query = select(func.count(User.id)).where(User.deleted_at.is_(None))
        if not include_inactive:
            query = query.where(User.is_active.is_(True))
        result = await self.db.execute(query)
        return result.scalar_one()

    async def create(
        self,
        username: str,
        email: str,
        password_hash: str,
        display_name: Optional[str] = None,
        role: str = "user",
    ) -> User:
        """
        Create a new user.

        Args:
            username: Unique username.
            email: Unique email address.
            password_hash: Hashed password.
            display_name: Display name (optional).
            role: User role. Defaults to "user".

        Returns:
            Created User object.
        """
        user = User(
            username=username,
            email=email,
            password_hash=password_hash,
            display_name=display_name,
            role=role,
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def update(
        self,
        user_id: UUID,
        **kwargs: dict,
    ) -> Optional[User]:
        """
        Update user attributes.

        Args:
            user_id: User UUID.
            **kwargs: Attributes to update.

        Returns:
            Updated User if found, None otherwise.
        """
        # Remove None values
        update_data = {k: v for k, v in kwargs.items() if v is not None}
        if not update_data:
            return await self.get_by_id(user_id)

        await self.db.execute(
            update(User).where(User.id == user_id).values(**update_data)
        )
        await self.db.flush()
        return await self.get_by_id(user_id)

    async def update_password(self, user_id: UUID, password_hash: str) -> bool:
        """
        Update user password.

        Args:
            user_id: User UUID.
            password_hash: New hashed password.

        Returns:
            True if updated, False otherwise.
        """
        result = await self.db.execute(
            update(User)
            .where(User.id == user_id, User.deleted_at.is_(None))
            .values(password_hash=password_hash)
        )
        await self.db.flush()
        return result.rowcount > 0

    async def update_role(self, user_id: UUID, role: str) -> Optional[User]:
        """
        Update user role.

        Args:
            user_id: User UUID.
            role: New role.

        Returns:
            Updated User if found, None otherwise.
        """
        return await self.update(user_id, role=role)

    async def soft_delete(self, user_id: UUID) -> bool:
        """
        Soft delete a user.

        Args:
            user_id: User UUID.

        Returns:
            True if deleted, False otherwise.
        """
        result = await self.db.execute(
            update(User)
            .where(User.id == user_id, User.deleted_at.is_(None))
            .values(deleted_at=datetime.utcnow(), is_active=False)
        )
        await self.db.flush()
        return result.rowcount > 0

    async def exists_by_username(self, username: str) -> bool:
        """
        Check if username exists.

        Args:
            username: Username to check.

        Returns:
            True if exists, False otherwise.
        """
        result = await self.db.execute(
            select(func.count(User.id)).where(
                User.username == username, User.deleted_at.is_(None)
            )
        )
        return result.scalar_one() > 0

    async def exists_by_email(self, email: str) -> bool:
        """
        Check if email exists.

        Args:
            email: Email to check.

        Returns:
            True if exists, False otherwise.
        """
        result = await self.db.execute(
            select(func.count(User.id)).where(
                User.email == email, User.deleted_at.is_(None)
            )
        )
        return result.scalar_one() > 0
