"""
Authentication Service.

認証関連のビジネスロジックを提供する。
"""

from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    AuthenticationError,
    PasswordMismatchError,
    UserAlreadyExistsError,
    UserNotFoundError,
    ValidationError,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import PasswordChangeRequest, UserCreate, UserUpdate
from app.utils.password import hash_password, validate_password_strength, verify_password


class AuthService:
    """
    Service for authentication operations.

    Handles user registration, login, password changes, and profile updates.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize AuthService.

        Args:
            db: Async database session.
        """
        self.db = db
        self.user_repo = UserRepository(db)

    async def register(self, data: UserCreate) -> User:
        """
        Register a new user.

        Args:
            data: User creation data.

        Returns:
            Created User object.

        Raises:
            ValidationError: If password validation fails.
            UserAlreadyExistsError: If username or email already exists.
        """
        # Validate password confirmation
        if data.password != data.password_confirm:
            raise PasswordMismatchError("パスワードと確認用パスワードが一致しません")

        # Validate password strength
        is_valid, errors = validate_password_strength(data.password)
        if not is_valid:
            raise ValidationError("パスワードが要件を満たしていません", details=errors)

        # Check if username exists
        if await self.user_repo.exists_by_username(data.username):
            raise UserAlreadyExistsError(field="username")

        # Check if email exists
        if await self.user_repo.exists_by_email(data.email):
            raise UserAlreadyExistsError(field="email")

        # Hash password and create user
        password_hash = hash_password(data.password)
        user = await self.user_repo.create(
            username=data.username,
            email=data.email,
            password_hash=password_hash,
            display_name=data.display_name,
        )

        return user

    async def authenticate(self, username: str, password: str) -> User:
        """
        Authenticate a user with username/email and password.

        Args:
            username: Username or email address.
            password: Plain text password.

        Returns:
            Authenticated User object.

        Raises:
            AuthenticationError: If credentials are invalid.
        """
        # Get user by username or email
        user = await self.user_repo.get_by_username_or_email(username)

        if not user:
            raise AuthenticationError("ユーザー名またはパスワードが正しくありません")

        if not user.is_active:
            raise AuthenticationError("このアカウントは無効化されています")

        if not verify_password(password, user.password_hash):
            raise AuthenticationError("ユーザー名またはパスワードが正しくありません")

        return user

    async def change_password(
        self,
        user_id: UUID,
        data: PasswordChangeRequest,
    ) -> bool:
        """
        Change user password.

        Args:
            user_id: User UUID.
            data: Password change request data.

        Returns:
            True if password changed successfully.

        Raises:
            UserNotFoundError: If user not found.
            AuthenticationError: If current password is incorrect.
            PasswordMismatchError: If new passwords don't match.
            ValidationError: If new password validation fails.
        """
        # Get user
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise UserNotFoundError(str(user_id))

        # Verify current password
        if not verify_password(data.current_password, user.password_hash):
            raise AuthenticationError("現在のパスワードが正しくありません")

        # Validate new password confirmation
        if data.new_password != data.new_password_confirm:
            raise PasswordMismatchError("新しいパスワードと確認用パスワードが一致しません")

        # Validate new password strength
        is_valid, errors = validate_password_strength(data.new_password)
        if not is_valid:
            raise ValidationError("新しいパスワードが要件を満たしていません", details=errors)

        # Update password
        new_password_hash = hash_password(data.new_password)
        return await self.user_repo.update_password(user_id, new_password_hash)

    async def update_profile(
        self,
        user_id: UUID,
        data: UserUpdate,
    ) -> Optional[User]:
        """
        Update user profile.

        Args:
            user_id: User UUID.
            data: Profile update data.

        Returns:
            Updated User object.

        Raises:
            UserNotFoundError: If user not found.
            UserAlreadyExistsError: If email already exists.
        """
        # Get user
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise UserNotFoundError(str(user_id))

        # Check if email is being changed and if it's already taken
        if data.email and data.email != user.email:
            if await self.user_repo.exists_by_email(data.email):
                raise UserAlreadyExistsError(field="email")

        # Update user
        update_data = data.model_dump(exclude_unset=True)
        return await self.user_repo.update(user_id, **update_data)

    async def get_current_user(self, user_id: UUID) -> Optional[User]:
        """
        Get current user by ID.

        Args:
            user_id: User UUID.

        Returns:
            User object if found, None otherwise.
        """
        return await self.user_repo.get_by_id(user_id)
