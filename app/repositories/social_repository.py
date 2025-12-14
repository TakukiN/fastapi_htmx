"""
Social Repository.

いいね・お気に入り・閲覧履歴データへのアクセスを抽象化するリポジトリクラス。
"""

from datetime import datetime, timedelta
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.favorite import Favorite
from app.models.like import Like
from app.models.media import Media
from app.models.view_history import ViewHistory


class SocialRepository:
    """
    Repository for social features data access.

    Provides methods for like, favorite, and view history operations.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize SocialRepository.

        Args:
            db: Async database session.
        """
        self.db = db

    # ============== Like Operations ==============

    async def get_like(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> Optional[Like]:
        """
        Get like by user and media.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            Like if exists, None otherwise.
        """
        result = await self.db.execute(
            select(Like).where(
                Like.user_id == user_id,
                Like.media_id == media_id,
            )
        )
        return result.scalar_one_or_none()

    async def create_like(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> Like:
        """
        Create a like.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            Created Like object.
        """
        like = Like(user_id=user_id, media_id=media_id)
        self.db.add(like)
        await self.db.flush()
        await self.db.refresh(like)
        return like

    async def delete_like(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> bool:
        """
        Delete a like.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            True if deleted, False if not found.
        """
        result = await self.db.execute(
            delete(Like).where(
                Like.user_id == user_id,
                Like.media_id == media_id,
            )
        )
        await self.db.flush()
        return result.rowcount > 0

    async def count_likes(self, media_id: UUID) -> int:
        """
        Count likes for a media.

        Args:
            media_id: Media UUID.

        Returns:
            Like count.
        """
        result = await self.db.execute(
            select(func.count(Like.id)).where(Like.media_id == media_id)
        )
        return result.scalar_one()

    async def is_liked(self, user_id: UUID, media_id: UUID) -> bool:
        """
        Check if user liked a media.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            True if liked, False otherwise.
        """
        like = await self.get_like(user_id, media_id)
        return like is not None

    async def get_user_likes(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> Sequence[Like]:
        """
        Get user's likes.

        Args:
            user_id: User UUID.
            skip: Records to skip.
            limit: Maximum records.

        Returns:
            Sequence of Like objects.
        """
        result = await self.db.execute(
            select(Like)
            .where(Like.user_id == user_id)
            .order_by(Like.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    # ============== Favorite Operations ==============

    async def get_favorite(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> Optional[Favorite]:
        """
        Get favorite by user and media.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            Favorite if exists, None otherwise.
        """
        result = await self.db.execute(
            select(Favorite).where(
                Favorite.user_id == user_id,
                Favorite.media_id == media_id,
            )
        )
        return result.scalar_one_or_none()

    async def create_favorite(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> Favorite:
        """
        Create a favorite.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            Created Favorite object.
        """
        favorite = Favorite(user_id=user_id, media_id=media_id)
        self.db.add(favorite)
        await self.db.flush()
        await self.db.refresh(favorite)
        return favorite

    async def delete_favorite(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> bool:
        """
        Delete a favorite.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            True if deleted, False if not found.
        """
        result = await self.db.execute(
            delete(Favorite).where(
                Favorite.user_id == user_id,
                Favorite.media_id == media_id,
            )
        )
        await self.db.flush()
        return result.rowcount > 0

    async def count_favorites(self, media_id: UUID) -> int:
        """
        Count favorites for a media.

        Args:
            media_id: Media UUID.

        Returns:
            Favorite count.
        """
        result = await self.db.execute(
            select(func.count(Favorite.id)).where(Favorite.media_id == media_id)
        )
        return result.scalar_one()

    async def is_favorited(self, user_id: UUID, media_id: UUID) -> bool:
        """
        Check if user favorited a media.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            True if favorited, False otherwise.
        """
        favorite = await self.get_favorite(user_id, media_id)
        return favorite is not None

    async def get_user_favorites(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> Sequence[Media]:
        """
        Get user's favorite media.

        Args:
            user_id: User UUID.
            skip: Records to skip.
            limit: Maximum records.

        Returns:
            Sequence of Media objects.
        """
        result = await self.db.execute(
            select(Media)
            .join(Favorite, Media.id == Favorite.media_id)
            .where(Favorite.user_id == user_id)
            .order_by(Favorite.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def count_user_favorites(self, user_id: UUID) -> int:
        """
        Count user's favorites.

        Args:
            user_id: User UUID.

        Returns:
            Favorite count.
        """
        result = await self.db.execute(
            select(func.count(Favorite.id)).where(Favorite.user_id == user_id)
        )
        return result.scalar_one()

    # ============== View History Operations ==============

    async def get_recent_view(
        self,
        user_id: UUID,
        media_id: UUID,
        within_hours: int = 1,
    ) -> Optional[ViewHistory]:
        """
        Get recent view history.

        Args:
            user_id: User UUID.
            media_id: Media UUID.
            within_hours: Time window in hours.

        Returns:
            ViewHistory if exists within time window, None otherwise.
        """
        cutoff = datetime.utcnow() - timedelta(hours=within_hours)
        result = await self.db.execute(
            select(ViewHistory).where(
                ViewHistory.user_id == user_id,
                ViewHistory.media_id == media_id,
                ViewHistory.viewed_at >= cutoff,
            )
        )
        return result.scalar_one_or_none()

    async def create_view_history(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> ViewHistory:
        """
        Create view history record.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            Created ViewHistory object.
        """
        view_history = ViewHistory(user_id=user_id, media_id=media_id)
        self.db.add(view_history)
        await self.db.flush()
        await self.db.refresh(view_history)
        return view_history

    async def get_user_view_history(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> Sequence[ViewHistory]:
        """
        Get user's view history.

        Args:
            user_id: User UUID.
            skip: Records to skip.
            limit: Maximum records.

        Returns:
            Sequence of ViewHistory objects.
        """
        result = await self.db.execute(
            select(ViewHistory)
            .where(ViewHistory.user_id == user_id)
            .order_by(ViewHistory.viewed_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
