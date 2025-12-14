"""
Notification Repository.

通知のデータアクセス層を提供する。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.notification import Notification


class NotificationRepository:
    """
    通知リポジトリ.

    通知データのCRUD操作を提供する。
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize repository.

        Args:
            db: AsyncSession instance.
        """
        self.db = db

    async def get_by_id(
        self,
        notification_id: UUID,
        include_relations: bool = False,
    ) -> Optional[Notification]:
        """
        IDで通知を取得する.

        Args:
            notification_id: 通知ID
            include_relations: 関連エンティティを含めるか

        Returns:
            通知または None
        """
        query = select(Notification).where(Notification.id == notification_id)

        if include_relations:
            query = query.options(
                joinedload(Notification.user),
                joinedload(Notification.related_media),
                joinedload(Notification.related_comment),
                joinedload(Notification.related_user),
            )

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_user_notifications(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 50,
        unread_only: bool = False,
        notification_type: Optional[str] = None,
        include_relations: bool = False,
    ) -> list[Notification]:
        """
        ユーザーの通知一覧を取得する.

        Args:
            user_id: ユーザーID
            skip: スキップ数
            limit: 取得件数上限
            unread_only: 未読のみ取得するか
            notification_type: 通知種別でフィルタ
            include_relations: 関連エンティティを含めるか

        Returns:
            通知リスト
        """
        query = select(Notification).where(Notification.user_id == user_id)

        if unread_only:
            query = query.where(Notification.is_read == False)  # noqa: E712

        if notification_type:
            query = query.where(Notification.type == notification_type)

        if include_relations:
            query = query.options(
                joinedload(Notification.related_media),
                joinedload(Notification.related_comment),
                joinedload(Notification.related_user),
            )

        query = query.order_by(Notification.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().unique().all())

    async def count_user_notifications(
        self,
        user_id: UUID,
        unread_only: bool = False,
        notification_type: Optional[str] = None,
    ) -> int:
        """
        ユーザーの通知数をカウントする.

        Args:
            user_id: ユーザーID
            unread_only: 未読のみカウントするか
            notification_type: 通知種別でフィルタ

        Returns:
            通知数
        """
        query = select(func.count(Notification.id)).where(
            Notification.user_id == user_id
        )

        if unread_only:
            query = query.where(Notification.is_read == False)  # noqa: E712

        if notification_type:
            query = query.where(Notification.type == notification_type)

        result = await self.db.execute(query)
        return result.scalar() or 0

    async def create(
        self,
        user_id: UUID,
        notification_type: str,
        title: str,
        message: Optional[str] = None,
        related_media_id: Optional[UUID] = None,
        related_comment_id: Optional[UUID] = None,
        related_user_id: Optional[UUID] = None,
    ) -> Notification:
        """
        通知を作成する.

        Args:
            user_id: 通知先ユーザーID
            notification_type: 通知種別
            title: タイトル
            message: メッセージ
            related_media_id: 関連メディアID
            related_comment_id: 関連コメントID
            related_user_id: 関連ユーザーID

        Returns:
            作成された通知
        """
        notification = Notification(
            user_id=user_id,
            type=notification_type,
            title=title,
            message=message,
            related_media_id=related_media_id,
            related_comment_id=related_comment_id,
            related_user_id=related_user_id,
            is_read=False,
        )
        self.db.add(notification)
        await self.db.commit()
        await self.db.refresh(notification)
        return notification

    async def mark_as_read(self, notification: Notification) -> Notification:
        """
        通知を既読にする.

        Args:
            notification: 通知

        Returns:
            更新された通知
        """
        notification.is_read = True
        await self.db.commit()
        await self.db.refresh(notification)
        return notification

    async def mark_all_as_read(self, user_id: UUID) -> int:
        """
        ユーザーの全通知を既読にする.

        Args:
            user_id: ユーザーID

        Returns:
            更新された通知数
        """
        query = (
            update(Notification)
            .where(Notification.user_id == user_id)
            .where(Notification.is_read == False)  # noqa: E712
            .values(is_read=True)
        )
        result = await self.db.execute(query)
        await self.db.commit()
        return result.rowcount

    async def delete(self, notification: Notification) -> None:
        """
        通知を削除する.

        Args:
            notification: 削除対象の通知
        """
        await self.db.delete(notification)
        await self.db.commit()

    async def delete_old_notifications(
        self,
        user_id: UUID,
        days: int = 30,
    ) -> int:
        """
        古い通知を削除する.

        Args:
            user_id: ユーザーID
            days: 削除対象の日数（これより古い通知を削除）

        Returns:
            削除された通知数
        """
        from datetime import timedelta

        cutoff_date = datetime.utcnow() - timedelta(days=days)

        query = select(Notification).where(
            Notification.user_id == user_id,
            Notification.created_at < cutoff_date,
            Notification.is_read == True,  # noqa: E712
        )
        result = await self.db.execute(query)
        notifications = result.scalars().all()

        count = 0
        for notification in notifications:
            await self.db.delete(notification)
            count += 1

        await self.db.commit()
        return count

    async def check_duplicate_notification(
        self,
        user_id: UUID,
        notification_type: str,
        related_media_id: Optional[UUID] = None,
        related_comment_id: Optional[UUID] = None,
        related_user_id: Optional[UUID] = None,
        within_hours: int = 24,
    ) -> bool:
        """
        重複通知をチェックする.

        同じ条件の通知が指定時間内に存在するかチェック。

        Args:
            user_id: ユーザーID
            notification_type: 通知種別
            related_media_id: 関連メディアID
            related_comment_id: 関連コメントID
            related_user_id: 関連ユーザーID
            within_hours: チェック対象の時間範囲

        Returns:
            重複が存在する場合True
        """
        from datetime import timedelta

        cutoff_time = datetime.utcnow() - timedelta(hours=within_hours)

        query = select(func.count(Notification.id)).where(
            Notification.user_id == user_id,
            Notification.type == notification_type,
            Notification.created_at >= cutoff_time,
        )

        if related_media_id:
            query = query.where(Notification.related_media_id == related_media_id)
        if related_comment_id:
            query = query.where(Notification.related_comment_id == related_comment_id)
        if related_user_id:
            query = query.where(Notification.related_user_id == related_user_id)

        result = await self.db.execute(query)
        count = result.scalar() or 0
        return count > 0
