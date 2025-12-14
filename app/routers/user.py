"""
User Management Router.

ユーザー管理（管理者機能）のAPIエンドポイントを定義する。
"""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import require_admin
from app.middleware.csrf import validate_csrf_token
from app.models.user import User
from app.schemas.user import (
    MessageResponse,
    RoleChangeRequest,
    UserListResponse,
    UserResponse,
)
from app.services.user_service import UserService

router = APIRouter()


@router.get("/", response_model=UserListResponse)
async def list_users(
    page: int = Query(1, ge=1, description="ページ番号"),
    page_size: int = Query(20, ge=1, le=100, description="ページサイズ"),
    include_inactive: bool = Query(False, description="無効ユーザーを含む"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> UserListResponse:
    """
    ユーザー一覧API（管理者専用）.

    全ユーザーの一覧をページネーション付きで取得する。

    Args:
        page: ページ番号
        page_size: ページサイズ
        include_inactive: 無効ユーザーを含むかどうか
        db: データベースセッション

    Returns:
        ページネーションされたユーザー一覧
    """
    user_service = UserService(db)
    users, total = await user_service.get_users(
        page=page,
        page_size=page_size,
        include_inactive=include_inactive,
    )

    return UserListResponse(
        users=[UserResponse.model_validate(user) for user in users],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> UserResponse:
    """
    ユーザー詳細取得API（管理者専用）.

    指定されたユーザーの詳細情報を取得する。

    Args:
        user_id: ユーザーID
        db: データベースセッション

    Returns:
        ユーザー情報

    Raises:
        UserNotFoundError: ユーザーが見つからない場合
    """
    user_service = UserService(db)
    user = await user_service.get_user_by_id(user_id)
    return UserResponse.model_validate(user)


@router.put("/{user_id}/role", response_model=UserResponse)
async def change_user_role(
    user_id: UUID,
    data: RoleChangeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
    _: bool = Depends(validate_csrf_token),
) -> UserResponse:
    """
    権限変更API（管理者専用）.

    指定されたユーザーの権限を変更する。

    Args:
        user_id: 対象ユーザーID
        data: 権限変更データ
        db: データベースセッション
        current_user: 現在のユーザー（管理者）

    Returns:
        更新後のユーザー情報

    Raises:
        UserNotFoundError: ユーザーが見つからない場合
        ValidationError: 無効な権限の場合
        ForbiddenError: 自分自身の権限を変更しようとした場合
    """
    user_service = UserService(db)
    user = await user_service.change_role(
        user_id=user_id,
        new_role=data.role,
        current_user_id=current_user.id,
    )
    return UserResponse.model_validate(user)


@router.delete("/{user_id}", response_model=MessageResponse)
async def delete_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
    _: bool = Depends(validate_csrf_token),
) -> MessageResponse:
    """
    ユーザー削除API（管理者専用）.

    指定されたユーザーを論理削除する。

    Args:
        user_id: 対象ユーザーID
        db: データベースセッション
        current_user: 現在のユーザー（管理者）

    Returns:
        削除成功メッセージ

    Raises:
        UserNotFoundError: ユーザーが見つからない場合
        ForbiddenError: 自分自身を削除しようとした場合
    """
    user_service = UserService(db)
    await user_service.delete_user(
        user_id=user_id,
        current_user_id=current_user.id,
    )
    return MessageResponse(message="ユーザーを削除しました")
