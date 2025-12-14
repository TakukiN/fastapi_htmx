"""
User Management Service.

ユーザー管理（管理者機能）のビジネスロジックを提供する。
"""

from typing import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import UserRole
from app.exceptions import ForbiddenError, UserNotFoundError, ValidationError
from app.models.user import User
from app.repositories.user_repository import UserRepository


class UserService:
    """
    Service for user management operations.

    Handles user listing, role changes, and deletion (admin functions).
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize UserService.

        Args:
            db: Async database session.
        """
        self.db = db
        self.user_repo = UserRepository(db)

    async def get_users(
        self,
        page: int = 1,
        page_size: int = 20,
        include_inactive: bool = False,
    ) -> tuple[Sequence[User], int]:
        """
        Get paginated list of users.

        Args:
            page: Page number (1-indexed).
            page_size: Number of users per page.
            include_inactive: Include inactive users.

        Returns:
            Tuple of (users list, total count).
        """
        skip = (page - 1) * page_size
        users = await self.user_repo.get_all(
            skip=skip,
            limit=page_size,
            include_inactive=include_inactive,
        )
        total = await self.user_repo.count(include_inactive=include_inactive)

        return users, total

    async def get_user_by_id(self, user_id: UUID) -> User:
        """
        Get user by ID.

        Args:
            user_id: User UUID.

        Returns:
            User object.

        Raises:
            UserNotFoundError: If user not found.
        """
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise UserNotFoundError(str(user_id))
        return user

    async def change_role(
        self,
        user_id: UUID,
        new_role: str,
        current_user_id: UUID,
    ) -> User:
        """
        Change user role.

        Args:
            user_id: Target user UUID.
            new_role: New role to assign.
            current_user_id: Current admin user UUID.

        Returns:
            Updated User object.

        Raises:
            UserNotFoundError: If user not found.
            ValidationError: If role is invalid.
            ForbiddenError: If trying to change own role.
        """
        # Validate role
        valid_roles = [role.value for role in UserRole]
        if new_role not in valid_roles:
            raise ValidationError(
                f"無効な権限です。有効な値: {', '.join(valid_roles)}"
            )

        # Prevent changing own role
        if user_id == current_user_id:
            raise ForbiddenError("自分自身の権限は変更できません")

        # Get user
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise UserNotFoundError(str(user_id))

        # Update role
        updated_user = await self.user_repo.update_role(user_id, new_role)
        return updated_user

    async def delete_user(
        self,
        user_id: UUID,
        current_user_id: UUID,
    ) -> bool:
        """
        Soft delete user.

        Args:
            user_id: Target user UUID.
            current_user_id: Current admin user UUID.

        Returns:
            True if deleted.

        Raises:
            UserNotFoundError: If user not found.
            ForbiddenError: If trying to delete own account.
        """
        # Prevent self-deletion
        if user_id == current_user_id:
            raise ForbiddenError("自分自身を削除することはできません")

        # Get user
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise UserNotFoundError(str(user_id))

        # Soft delete
        return await self.user_repo.soft_delete(user_id)
