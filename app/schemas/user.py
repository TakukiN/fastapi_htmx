"""
User Schemas.

ユーザー関連のPydanticスキーマを定義する。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserBase(BaseModel):
    """Base schema for user data."""

    username: str = Field(..., min_length=3, max_length=50, description="ユーザー名")
    email: EmailStr = Field(..., description="メールアドレス")
    display_name: Optional[str] = Field(None, max_length=100, description="表示名")


class UserCreate(UserBase):
    """Schema for creating a new user."""

    password: str = Field(..., min_length=8, description="パスワード")
    password_confirm: str = Field(..., description="パスワード確認")


class UserUpdate(BaseModel):
    """Schema for updating user profile."""

    display_name: Optional[str] = Field(None, max_length=100, description="表示名")
    email: Optional[EmailStr] = Field(None, description="メールアドレス")


class UserResponse(BaseModel):
    """Schema for user response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(..., description="ユーザーID")
    username: str = Field(..., description="ユーザー名")
    email: str = Field(..., description="メールアドレス")
    display_name: Optional[str] = Field(None, description="表示名")
    role: str = Field(..., description="ユーザー権限")
    is_active: bool = Field(..., description="アカウント有効フラグ")
    created_at: datetime = Field(..., description="作成日時")
    updated_at: datetime = Field(..., description="更新日時")


class UserListResponse(BaseModel):
    """Schema for paginated user list response."""

    users: list[UserResponse] = Field(..., description="ユーザーリスト")
    total: int = Field(..., description="総件数")
    page: int = Field(..., description="現在のページ")
    page_size: int = Field(..., description="ページサイズ")


class LoginRequest(BaseModel):
    """Schema for login request."""

    username: str = Field(..., description="ユーザー名またはメールアドレス")
    password: str = Field(..., description="パスワード")


class LoginResponse(BaseModel):
    """Schema for login response."""

    message: str = Field(..., description="メッセージ")
    user: UserResponse = Field(..., description="ユーザー情報")


class PasswordChangeRequest(BaseModel):
    """Schema for password change request."""

    current_password: str = Field(..., description="現在のパスワード")
    new_password: str = Field(..., min_length=8, description="新しいパスワード")
    new_password_confirm: str = Field(..., description="新しいパスワード確認")


class RoleChangeRequest(BaseModel):
    """Schema for role change request."""

    role: str = Field(..., pattern="^(admin|user)$", description="新しい権限")


class MessageResponse(BaseModel):
    """Schema for simple message response."""

    message: str = Field(..., description="メッセージ")
