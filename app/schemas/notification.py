"""
Notification Schemas.

通知関連のPydanticスキーマを定義する。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NotificationUserResponse(BaseModel):
    """通知関連ユーザーレスポンス."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    display_name: Optional[str] = None


class NotificationMediaResponse(BaseModel):
    """通知関連メディアレスポンス."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: Optional[str] = None
    type: str


class NotificationResponse(BaseModel):
    """通知レスポンススキーマ."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    type: str
    title: str
    message: Optional[str] = None
    is_read: bool
    related_media_id: Optional[UUID] = None
    related_comment_id: Optional[UUID] = None
    related_user_id: Optional[UUID] = None
    created_at: datetime
    related_user: Optional[NotificationUserResponse] = None
    related_media: Optional[NotificationMediaResponse] = None

    @classmethod
    def from_notification(
        cls,
        notification,
        include_relations: bool = False,
    ) -> "NotificationResponse":
        """
        Notificationモデルからレスポンスを作成する.

        Args:
            notification: Notificationモデルインスタンス
            include_relations: 関連エンティティを含めるか

        Returns:
            NotificationResponseインスタンス
        """
        related_user = None
        related_media = None

        if include_relations:
            if notification.related_user:
                related_user = NotificationUserResponse(
                    id=notification.related_user.id,
                    username=notification.related_user.username,
                    display_name=notification.related_user.display_name,
                )
            if notification.related_media:
                related_media = NotificationMediaResponse(
                    id=notification.related_media.id,
                    title=notification.related_media.title,
                    type=notification.related_media.type,
                )

        return cls(
            id=notification.id,
            user_id=notification.user_id,
            type=notification.type,
            title=notification.title,
            message=notification.message,
            is_read=notification.is_read,
            related_media_id=notification.related_media_id,
            related_comment_id=notification.related_comment_id,
            related_user_id=notification.related_user_id,
            created_at=notification.created_at,
            related_user=related_user,
            related_media=related_media,
        )


class NotificationListResponse(BaseModel):
    """通知一覧レスポンススキーマ."""

    notifications: list[NotificationResponse]
    total: int
    unread_count: int
    page: int
    page_size: int


class UnreadCountResponse(BaseModel):
    """未読数レスポンススキーマ."""

    unread_count: int


class MarkReadResponse(BaseModel):
    """既読更新レスポンススキーマ."""

    notification_id: UUID
    is_read: bool


class MarkAllReadResponse(BaseModel):
    """全既読更新レスポンススキーマ."""

    updated_count: int
