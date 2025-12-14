"""
Admin Service.

運営管理機能のビジネスロジックを提供する。
"""

from datetime import date, datetime, timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select, update, delete, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.user import User
from app.models.media import Media
from app.models.comment import Comment
from app.models.notification import Notification
from app.models.tag import Tag


class AdminService:
    """
    運営管理サービス.

    ユーザー管理、コンテンツ管理、システム管理機能を提供する。
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize service.

        Args:
            db: AsyncSession instance.
        """
        self.db = db

    # ユーザー管理

    async def get_users(
        self,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[User], int]:
        """
        ユーザー一覧を取得する.

        Args:
            role: ロールフィルタ
            is_active: アクティブフィルタ
            search: 検索キーワード
            limit: 取得件数
            offset: オフセット

        Returns:
            ユーザーリストと総数
        """
        query = select(User)

        if role:
            query = query.where(User.role == role)

        if is_active is not None:
            query = query.where(User.is_active == is_active)

        if search:
            query = query.where(
                or_(
                    User.username.ilike(f"%{search}%"),
                    User.email.ilike(f"%{search}%"),
                    User.display_name.ilike(f"%{search}%"),
                )
            )

        # 総数カウント
        count_query = select(func.count()).select_from(query.subquery())
        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0

        # ページネーション
        query = query.order_by(User.created_at.desc()).limit(limit).offset(offset)
        result = await self.db.execute(query)
        users = list(result.scalars().all())

        return users, total

    async def get_user_detail(self, user_id: UUID) -> Optional[dict]:
        """
        ユーザー詳細を取得する.

        Args:
            user_id: ユーザーID

        Returns:
            ユーザー詳細情報
        """
        query = select(User).where(User.id == user_id)
        result = await self.db.execute(query)
        user = result.scalars().first()

        if not user:
            return None

        # 投稿数
        media_count_query = select(func.count(Media.id)).where(Media.user_id == user_id)
        media_result = await self.db.execute(media_count_query)
        media_count = media_result.scalar() or 0

        # コメント数
        comment_count_query = select(func.count(Comment.id)).where(Comment.user_id == user_id)
        comment_result = await self.db.execute(comment_count_query)
        comment_count = comment_result.scalar() or 0

        return {
            "user": user,
            "stats": {
                "media_count": media_count,
                "comment_count": comment_count,
            },
        }

    async def update_user_role(
        self,
        user_id: UUID,
        role: str,
    ) -> Optional[User]:
        """
        ユーザーのロールを更新する.

        Args:
            user_id: ユーザーID
            role: 新しいロール

        Returns:
            更新されたユーザー
        """
        valid_roles = ["user", "moderator", "admin"]
        if role not in valid_roles:
            raise ValueError(f"無効なロールです: {role}")

        query = select(User).where(User.id == user_id)
        result = await self.db.execute(query)
        user = result.scalars().first()

        if not user:
            return None

        user.role = role
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def update_user_status(
        self,
        user_id: UUID,
        is_active: bool,
    ) -> Optional[User]:
        """
        ユーザーのアクティブ状態を更新する.

        Args:
            user_id: ユーザーID
            is_active: アクティブ状態

        Returns:
            更新されたユーザー
        """
        query = select(User).where(User.id == user_id)
        result = await self.db.execute(query)
        user = result.scalars().first()

        if not user:
            return None

        user.is_active = is_active
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def ban_user(
        self,
        user_id: UUID,
        reason: Optional[str] = None,
        banned_by: Optional[UUID] = None,
    ) -> Optional[User]:
        """
        ユーザーをBANする.

        Args:
            user_id: ユーザーID
            reason: BAN理由
            banned_by: 実行者ID

        Returns:
            BANされたユーザー
        """
        user = await self.update_user_status(user_id, is_active=False)

        if user and reason:
            # BAN通知を作成（オプション）
            notification = Notification(
                user_id=user_id,
                type="system",
                title="アカウント停止のお知らせ",
                message=f"あなたのアカウントは以下の理由で停止されました: {reason}",
            )
            self.db.add(notification)
            await self.db.commit()

        return user

    # コンテンツ管理

    async def get_reported_content(
        self,
        content_type: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[dict]:
        """
        報告されたコンテンツを取得する.

        Args:
            content_type: コンテンツタイプ（media, comment）
            limit: 取得件数
            offset: オフセット

        Returns:
            報告コンテンツリスト
        """
        # 注：Report モデルが別途必要
        # ここでは仮実装として空リストを返す
        return []

    async def delete_media(
        self,
        media_id: UUID,
        reason: Optional[str] = None,
        deleted_by: Optional[UUID] = None,
    ) -> bool:
        """
        メディアを削除する.

        Args:
            media_id: メディアID
            reason: 削除理由
            deleted_by: 実行者ID

        Returns:
            削除成功したか
        """
        query = select(Media).where(Media.id == media_id)
        result = await self.db.execute(query)
        media = result.scalars().first()

        if not media:
            return False

        # 投稿者に通知
        if media.user_id:
            notification = Notification(
                user_id=media.user_id,
                type="system",
                title="投稿削除のお知らせ",
                message=f"あなたの投稿「{media.title}」は削除されました。{f'理由: {reason}' if reason else ''}",
            )
            self.db.add(notification)

        await self.db.delete(media)
        await self.db.commit()
        return True

    async def delete_comment(
        self,
        comment_id: UUID,
        reason: Optional[str] = None,
        deleted_by: Optional[UUID] = None,
    ) -> bool:
        """
        コメントを削除する.

        Args:
            comment_id: コメントID
            reason: 削除理由
            deleted_by: 実行者ID

        Returns:
            削除成功したか
        """
        query = select(Comment).where(Comment.id == comment_id)
        result = await self.db.execute(query)
        comment = result.scalars().first()

        if not comment:
            return False

        # コメント投稿者に通知
        if comment.user_id:
            notification = Notification(
                user_id=comment.user_id,
                type="system",
                title="コメント削除のお知らせ",
                message=f"あなたのコメントは削除されました。{f'理由: {reason}' if reason else ''}",
            )
            self.db.add(notification)

        await self.db.delete(comment)
        await self.db.commit()
        return True

    # システム管理

    async def get_system_stats(self) -> dict:
        """
        システム統計を取得する.

        Returns:
            システム統計
        """
        # ユーザー統計
        total_users_query = select(func.count(User.id))
        total_users_result = await self.db.execute(total_users_query)
        total_users = total_users_result.scalar() or 0

        active_users_query = select(func.count(User.id)).where(User.is_active == True)  # noqa: E712
        active_users_result = await self.db.execute(active_users_query)
        active_users = active_users_result.scalar() or 0

        # メディア統計
        total_medias_query = select(func.count(Media.id))
        total_medias_result = await self.db.execute(total_medias_query)
        total_medias = total_medias_result.scalar() or 0

        # コメント統計
        total_comments_query = select(func.count(Comment.id))
        total_comments_result = await self.db.execute(total_comments_query)
        total_comments = total_comments_result.scalar() or 0

        # タグ統計
        total_tags_query = select(func.count(Tag.id))
        total_tags_result = await self.db.execute(total_tags_query)
        total_tags = total_tags_result.scalar() or 0

        # 今日の新規
        today = date.today()
        new_users_query = select(func.count(User.id)).where(
            func.date(User.created_at) == today
        )
        new_users_result = await self.db.execute(new_users_query)
        new_users_today = new_users_result.scalar() or 0

        new_medias_query = select(func.count(Media.id)).where(
            func.date(Media.created_at) == today
        )
        new_medias_result = await self.db.execute(new_medias_query)
        new_medias_today = new_medias_result.scalar() or 0

        return {
            "users": {
                "total": total_users,
                "active": active_users,
                "new_today": new_users_today,
            },
            "medias": {
                "total": total_medias,
                "new_today": new_medias_today,
            },
            "comments": {
                "total": total_comments,
            },
            "tags": {
                "total": total_tags,
            },
        }

    async def get_activity_log(
        self,
        user_id: Optional[UUID] = None,
        action_type: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        """
        アクティビティログを取得する.

        Args:
            user_id: ユーザーIDフィルタ
            action_type: アクションタイプフィルタ
            limit: 取得件数
            offset: オフセット

        Returns:
            アクティビティログリスト
        """
        # 注：ActivityLog モデルが別途必要
        # ここでは仮実装として空リストを返す
        return []

    async def send_system_notification(
        self,
        title: str,
        message: str,
        target_users: Optional[list[UUID]] = None,
        target_role: Optional[str] = None,
    ) -> int:
        """
        システム通知を送信する.

        Args:
            title: 通知タイトル
            message: 通知メッセージ
            target_users: 対象ユーザーIDリスト（Noneで全員）
            target_role: 対象ロール

        Returns:
            送信数
        """
        # 対象ユーザーを取得
        query = select(User).where(User.is_active == True)  # noqa: E712

        if target_users:
            query = query.where(User.id.in_(target_users))
        elif target_role:
            query = query.where(User.role == target_role)

        result = await self.db.execute(query)
        users = result.scalars().all()

        # 通知を作成
        count = 0
        for user in users:
            notification = Notification(
                user_id=user.id,
                type="system",
                title=title,
                message=message,
            )
            self.db.add(notification)
            count += 1

        await self.db.commit()
        return count

    async def get_user_sessions(
        self,
        user_id: UUID,
    ) -> list[dict]:
        """
        ユーザーのセッション情報を取得する.

        Args:
            user_id: ユーザーID

        Returns:
            セッション情報リスト
        """
        # 注：Session管理が別途必要
        # ここでは仮実装として空リストを返す
        return []

    async def invalidate_user_sessions(
        self,
        user_id: UUID,
    ) -> bool:
        """
        ユーザーの全セッションを無効化する.

        Args:
            user_id: ユーザーID

        Returns:
            成功したか
        """
        # 注：Session管理が別途必要
        # ここでは仮実装としてTrueを返す
        return True

    # 一括操作

    async def bulk_delete_users(
        self,
        user_ids: list[UUID],
        deleted_by: Optional[UUID] = None,
    ) -> int:
        """
        ユーザーを一括削除する.

        Args:
            user_ids: ユーザーIDリスト
            deleted_by: 実行者ID

        Returns:
            削除数
        """
        query = delete(User).where(User.id.in_(user_ids))
        result = await self.db.execute(query)
        await self.db.commit()
        return result.rowcount

    async def bulk_ban_users(
        self,
        user_ids: list[UUID],
        reason: Optional[str] = None,
        banned_by: Optional[UUID] = None,
    ) -> int:
        """
        ユーザーを一括BANする.

        Args:
            user_ids: ユーザーIDリスト
            reason: BAN理由
            banned_by: 実行者ID

        Returns:
            BAN数
        """
        query = (
            update(User)
            .where(User.id.in_(user_ids))
            .values(is_active=False)
        )
        result = await self.db.execute(query)
        await self.db.commit()
        return result.rowcount
