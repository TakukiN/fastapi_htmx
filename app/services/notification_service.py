"""
Notification Service.

通知のビジネスロジックを提供する。
"""

from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import NotFoundError, ForbiddenError
from app.models.notification import Notification
from app.models.user import User
from app.repositories.notification_repository import NotificationRepository


# 通知種別定数
class NotificationType:
    """通知種別."""

    NEW_POST = "new_post"
    COMMENT = "comment"
    LIKE = "like"
    MENTION = "mention"
    REPLY = "reply"
    FOLLOW = "follow"
    SYSTEM = "system"


class NotificationService:
    """
    通知サービス.

    通知のビジネスロジックを実装する。
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize service.

        Args:
            db: AsyncSession instance.
        """
        self.db = db
        self.repository = NotificationRepository(db)

    async def get_notification(
        self,
        notification_id: UUID,
        user: User,
        include_relations: bool = False,
    ) -> Notification:
        """
        通知を取得する.

        Args:
            notification_id: 通知ID
            user: リクエストユーザー
            include_relations: 関連エンティティを含めるか

        Returns:
            通知

        Raises:
            NotFoundError: 通知が見つからない場合
            ForbiddenError: 権限がない場合
        """
        notification = await self.repository.get_by_id(
            notification_id, include_relations=include_relations
        )
        if not notification:
            raise NotFoundError("通知が見つかりません")

        # 所有者チェック
        if notification.user_id != user.id:
            raise ForbiddenError("この通知へのアクセス権限がありません")

        return notification

    async def get_user_notifications(
        self,
        user: User,
        skip: int = 0,
        limit: int = 50,
        unread_only: bool = False,
        notification_type: Optional[str] = None,
        include_relations: bool = False,
    ) -> list[Notification]:
        """
        ユーザーの通知一覧を取得する.

        Args:
            user: ユーザー
            skip: スキップ数
            limit: 取得件数上限
            unread_only: 未読のみ取得するか
            notification_type: 通知種別でフィルタ
            include_relations: 関連エンティティを含めるか

        Returns:
            通知リスト
        """
        return await self.repository.get_user_notifications(
            user_id=user.id,
            skip=skip,
            limit=limit,
            unread_only=unread_only,
            notification_type=notification_type,
            include_relations=include_relations,
        )

    async def count_notifications(
        self,
        user: User,
        unread_only: bool = False,
        notification_type: Optional[str] = None,
    ) -> int:
        """
        ユーザーの通知数をカウントする.

        Args:
            user: ユーザー
            unread_only: 未読のみカウントするか
            notification_type: 通知種別でフィルタ

        Returns:
            通知数
        """
        return await self.repository.count_user_notifications(
            user_id=user.id,
            unread_only=unread_only,
            notification_type=notification_type,
        )

    async def get_unread_count(self, user: User) -> int:
        """
        未読通知数を取得する.

        Args:
            user: ユーザー

        Returns:
            未読通知数
        """
        return await self.repository.count_user_notifications(
            user_id=user.id,
            unread_only=True,
        )

    async def mark_as_read(
        self,
        notification_id: UUID,
        user: User,
    ) -> Notification:
        """
        通知を既読にする.

        Args:
            notification_id: 通知ID
            user: リクエストユーザー

        Returns:
            更新された通知

        Raises:
            NotFoundError: 通知が見つからない場合
            ForbiddenError: 権限がない場合
        """
        notification = await self.get_notification(notification_id, user)
        return await self.repository.mark_as_read(notification)

    async def mark_all_as_read(self, user: User) -> int:
        """
        全通知を既読にする.

        Args:
            user: ユーザー

        Returns:
            更新された通知数
        """
        return await self.repository.mark_all_as_read(user.id)

    # 通知生成メソッド

    async def create_new_post_notification(
        self,
        recipient_id: UUID,
        poster: User,
        media_id: UUID,
        media_title: str,
    ) -> Notification:
        """
        新規投稿通知を生成する.

        Args:
            recipient_id: 通知先ユーザーID
            poster: 投稿者
            media_id: メディアID
            media_title: メディアタイトル

        Returns:
            作成された通知
        """
        # 重複チェック
        is_duplicate = await self.repository.check_duplicate_notification(
            user_id=recipient_id,
            notification_type=NotificationType.NEW_POST,
            related_media_id=media_id,
            related_user_id=poster.id,
            within_hours=1,
        )
        if is_duplicate:
            # 既存の通知を取得して返す
            notifications = await self.repository.get_user_notifications(
                user_id=recipient_id,
                limit=1,
                notification_type=NotificationType.NEW_POST,
            )
            if notifications:
                return notifications[0]

        poster_name = poster.display_name or poster.username
        return await self.repository.create(
            user_id=recipient_id,
            notification_type=NotificationType.NEW_POST,
            title=f"{poster_name}さんが新しい投稿をしました",
            message=f"「{media_title}」",
            related_media_id=media_id,
            related_user_id=poster.id,
        )

    async def create_comment_notification(
        self,
        recipient_id: UUID,
        commenter: User,
        media_id: UUID,
        comment_id: UUID,
        comment_preview: str,
    ) -> Optional[Notification]:
        """
        コメント通知を生成する.

        自分自身へのコメントの場合は通知しない。

        Args:
            recipient_id: 通知先ユーザーID（メディア投稿者）
            commenter: コメント投稿者
            media_id: メディアID
            comment_id: コメントID
            comment_preview: コメントプレビュー（先頭50文字）

        Returns:
            作成された通知（自分自身の場合はNone）
        """
        # 自分自身へのコメントは通知しない
        if recipient_id == commenter.id:
            return None

        # 重複チェック
        is_duplicate = await self.repository.check_duplicate_notification(
            user_id=recipient_id,
            notification_type=NotificationType.COMMENT,
            related_comment_id=comment_id,
            within_hours=1,
        )
        if is_duplicate:
            return None

        commenter_name = commenter.display_name or commenter.username
        # プレビューを50文字に切り詰め
        preview = comment_preview[:50] + "..." if len(comment_preview) > 50 else comment_preview

        return await self.repository.create(
            user_id=recipient_id,
            notification_type=NotificationType.COMMENT,
            title=f"{commenter_name}さんがコメントしました",
            message=preview,
            related_media_id=media_id,
            related_comment_id=comment_id,
            related_user_id=commenter.id,
        )

    async def create_like_notification(
        self,
        recipient_id: UUID,
        liker: User,
        media_id: UUID,
        media_title: str,
    ) -> Optional[Notification]:
        """
        いいね通知を生成する.

        自分自身へのいいねの場合は通知しない。

        Args:
            recipient_id: 通知先ユーザーID（メディア投稿者）
            liker: いいねしたユーザー
            media_id: メディアID
            media_title: メディアタイトル

        Returns:
            作成された通知（自分自身の場合はNone）
        """
        # 自分自身へのいいねは通知しない
        if recipient_id == liker.id:
            return None

        # 重複チェック（同じユーザーからの同じメディアへのいいねは24時間に1回）
        is_duplicate = await self.repository.check_duplicate_notification(
            user_id=recipient_id,
            notification_type=NotificationType.LIKE,
            related_media_id=media_id,
            related_user_id=liker.id,
            within_hours=24,
        )
        if is_duplicate:
            return None

        liker_name = liker.display_name or liker.username
        return await self.repository.create(
            user_id=recipient_id,
            notification_type=NotificationType.LIKE,
            title=f"{liker_name}さんがいいねしました",
            message=f"「{media_title}」",
            related_media_id=media_id,
            related_user_id=liker.id,
        )

    async def create_system_notification(
        self,
        recipient_id: UUID,
        title: str,
        message: Optional[str] = None,
    ) -> Notification:
        """
        システム通知を生成する.

        Args:
            recipient_id: 通知先ユーザーID
            title: タイトル
            message: メッセージ

        Returns:
            作成された通知
        """
        return await self.repository.create(
            user_id=recipient_id,
            notification_type=NotificationType.SYSTEM,
            title=title,
            message=message,
        )

    async def create_bulk_notifications(
        self,
        recipient_ids: list[UUID],
        notification_type: str,
        title: str,
        message: Optional[str] = None,
        related_media_id: Optional[UUID] = None,
        related_user_id: Optional[UUID] = None,
    ) -> int:
        """
        複数ユーザーに一括通知を生成する.

        Args:
            recipient_ids: 通知先ユーザーIDリスト
            notification_type: 通知種別
            title: タイトル
            message: メッセージ
            related_media_id: 関連メディアID
            related_user_id: 関連ユーザーID

        Returns:
            作成された通知数
        """
        count = 0
        for recipient_id in recipient_ids:
            await self.repository.create(
                user_id=recipient_id,
                notification_type=notification_type,
                title=title,
                message=message,
                related_media_id=related_media_id,
                related_user_id=related_user_id,
            )
            count += 1
        return count

    async def cleanup_old_notifications(
        self,
        user: User,
        days: int = 30,
    ) -> int:
        """
        古い既読通知を削除する.

        Args:
            user: ユーザー
            days: 削除対象の日数

        Returns:
            削除された通知数
        """
        return await self.repository.delete_old_notifications(
            user_id=user.id,
            days=days,
        )
