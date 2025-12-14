"""
Notification Router.

通知関連のAPIエンドポイントを定義する。
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user
from app.middleware.csrf import validate_csrf_token
from app.models.user import User
from app.schemas.notification import (
    MarkAllReadResponse,
    MarkReadResponse,
    NotificationListResponse,
    NotificationResponse,
    UnreadCountResponse,
)
from app.services.notification_service import NotificationService

router = APIRouter()


@router.get("/notifications", response_model=NotificationListResponse)
async def get_notifications(
    page: int = Query(1, ge=1, description="ページ番号"),
    page_size: int = Query(20, ge=1, le=100, description="ページサイズ"),
    unread_only: bool = Query(False, description="未読のみ取得"),
    notification_type: Optional[str] = Query(None, description="通知種別フィルタ"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationListResponse:
    """
    通知一覧取得API.

    ログインユーザーの通知一覧を取得する。

    Args:
        page: ページ番号
        page_size: ページサイズ
        unread_only: 未読のみ取得するか
        notification_type: 通知種別でフィルタ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        通知一覧
    """
    notification_service = NotificationService(db)
    skip = (page - 1) * page_size

    notifications = await notification_service.get_user_notifications(
        user=current_user,
        skip=skip,
        limit=page_size,
        unread_only=unread_only,
        notification_type=notification_type,
        include_relations=True,
    )
    total = await notification_service.count_notifications(
        user=current_user,
        unread_only=unread_only,
        notification_type=notification_type,
    )
    unread_count = await notification_service.get_unread_count(current_user)

    return NotificationListResponse(
        notifications=[
            NotificationResponse.from_notification(n, include_relations=True)
            for n in notifications
        ],
        total=total,
        unread_count=unread_count,
        page=page,
        page_size=page_size,
    )


@router.get("/notifications/unread-count", response_model=UnreadCountResponse)
async def get_unread_count(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UnreadCountResponse:
    """
    未読通知数取得API.

    ログインユーザーの未読通知数を取得する。

    Args:
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        未読通知数
    """
    notification_service = NotificationService(db)
    unread_count = await notification_service.get_unread_count(current_user)

    return UnreadCountResponse(unread_count=unread_count)


@router.get("/notifications/{notification_id}", response_model=NotificationResponse)
async def get_notification(
    notification_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationResponse:
    """
    通知詳細取得API.

    指定通知の詳細を取得する。

    Args:
        notification_id: 通知ID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        通知詳細

    Raises:
        NotFoundError: 通知が見つからない場合
        ForbiddenError: 権限がない場合
    """
    notification_service = NotificationService(db)
    notification = await notification_service.get_notification(
        notification_id=notification_id,
        user=current_user,
        include_relations=True,
    )

    return NotificationResponse.from_notification(notification, include_relations=True)


@router.put("/notifications/{notification_id}/read", response_model=MarkReadResponse)
async def mark_as_read(
    notification_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> MarkReadResponse:
    """
    既読更新API.

    指定通知を既読にする。

    Args:
        notification_id: 通知ID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        更新結果

    Raises:
        NotFoundError: 通知が見つからない場合
        ForbiddenError: 権限がない場合
    """
    notification_service = NotificationService(db)
    notification = await notification_service.mark_as_read(
        notification_id=notification_id,
        user=current_user,
    )

    return MarkReadResponse(
        notification_id=notification.id,
        is_read=notification.is_read,
    )


@router.put("/notifications/read-all", response_model=MarkAllReadResponse)
async def mark_all_as_read(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> MarkAllReadResponse:
    """
    全既読API.

    ログインユーザーの全通知を既読にする。

    Args:
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        更新された通知数
    """
    notification_service = NotificationService(db)
    updated_count = await notification_service.mark_all_as_read(current_user)

    return MarkAllReadResponse(updated_count=updated_count)
