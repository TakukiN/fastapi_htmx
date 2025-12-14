"""
Social Service.

いいね・お気に入り関連のビジネスロジックを提供するサービスクラス。
"""

from typing import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import NotFoundError
from app.models.favorite import Favorite
from app.models.like import Like
from app.models.media import Media
from app.repositories.media_repository import MediaRepository
from app.repositories.social_repository import SocialRepository


class SocialService:
    """
    Service for social features business logic.

    Provides methods for like, favorite, and view count operations.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize SocialService.

        Args:
            db: Async database session.
        """
        self.db = db
        self.social_repository = SocialRepository(db)
        self.media_repository = MediaRepository(db)

    async def _verify_media_exists(self, media_id: UUID) -> Media:
        """
        Verify media exists.

        Args:
            media_id: Media UUID.

        Returns:
            Media object.

        Raises:
            NotFoundError: If media not found.
        """
        media = await self.media_repository.get_by_id(media_id)
        if not media:
            raise NotFoundError("メディア", str(media_id))
        return media

    # ============== Like Operations ==============

    async def toggle_like(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> bool:
        """
        Toggle like on a media.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            True if now liked, False if unliked.

        Raises:
            NotFoundError: If media not found.
        """
        await self._verify_media_exists(media_id)

        existing = await self.social_repository.get_like(user_id, media_id)
        if existing:
            await self.social_repository.delete_like(user_id, media_id)
            return False
        else:
            await self.social_repository.create_like(user_id, media_id)
            return True

    async def add_like(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> Like:
        """
        Add like to a media.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            Like object.

        Raises:
            NotFoundError: If media not found.
        """
        await self._verify_media_exists(media_id)

        existing = await self.social_repository.get_like(user_id, media_id)
        if existing:
            return existing

        return await self.social_repository.create_like(user_id, media_id)

    async def remove_like(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> bool:
        """
        Remove like from a media.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            True if removed, False if not found.
        """
        return await self.social_repository.delete_like(user_id, media_id)

    async def is_liked(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> bool:
        """
        Check if user liked a media.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            True if liked.
        """
        return await self.social_repository.is_liked(user_id, media_id)

    async def get_like_count(self, media_id: UUID) -> int:
        """
        Get like count for a media.

        Args:
            media_id: Media UUID.

        Returns:
            Like count.
        """
        return await self.social_repository.count_likes(media_id)

    # ============== Favorite Operations ==============

    async def toggle_favorite(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> bool:
        """
        Toggle favorite on a media.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            True if now favorited, False if unfavorited.

        Raises:
            NotFoundError: If media not found.
        """
        await self._verify_media_exists(media_id)

        existing = await self.social_repository.get_favorite(user_id, media_id)
        if existing:
            await self.social_repository.delete_favorite(user_id, media_id)
            return False
        else:
            await self.social_repository.create_favorite(user_id, media_id)
            return True

    async def add_favorite(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> Favorite:
        """
        Add media to favorites.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            Favorite object.

        Raises:
            NotFoundError: If media not found.
        """
        await self._verify_media_exists(media_id)

        existing = await self.social_repository.get_favorite(user_id, media_id)
        if existing:
            return existing

        return await self.social_repository.create_favorite(user_id, media_id)

    async def remove_favorite(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> bool:
        """
        Remove media from favorites.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            True if removed, False if not found.
        """
        return await self.social_repository.delete_favorite(user_id, media_id)

    async def is_favorited(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> bool:
        """
        Check if user favorited a media.

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            True if favorited.
        """
        return await self.social_repository.is_favorited(user_id, media_id)

    async def get_favorite_count(self, media_id: UUID) -> int:
        """
        Get favorite count for a media.

        Args:
            media_id: Media UUID.

        Returns:
            Favorite count.
        """
        return await self.social_repository.count_favorites(media_id)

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
        return await self.social_repository.get_user_favorites(
            user_id=user_id,
            skip=skip,
            limit=limit,
        )

    async def get_user_favorites_count(self, user_id: UUID) -> int:
        """
        Get count of user's favorites.

        Args:
            user_id: User UUID.

        Returns:
            Favorite count.
        """
        return await self.social_repository.count_user_favorites(user_id)

    # ============== View Count Operations ==============

    async def record_view(
        self,
        user_id: UUID,
        media_id: UUID,
    ) -> bool:
        """
        Record a view and increment view count if applicable.

        Follows rules:
        - Same user's consecutive views within 1 hour are not counted
        - Owner's views are not counted

        Args:
            user_id: User UUID.
            media_id: Media UUID.

        Returns:
            True if view was counted, False otherwise.
        """
        media = await self._verify_media_exists(media_id)

        # Owner's views don't count
        if media.user_id == user_id:
            return False

        # Check for recent view
        recent_view = await self.social_repository.get_recent_view(
            user_id=user_id,
            media_id=media_id,
            within_hours=1,
        )
        if recent_view:
            return False

        # Record view and increment count
        await self.social_repository.create_view_history(user_id, media_id)
        await self.media_repository.increment_view_count(media_id)

        return True

    async def get_media_social_stats(
        self,
        media_id: UUID,
        user_id: UUID = None,
    ) -> dict:
        """
        Get social statistics for a media.

        Args:
            media_id: Media UUID.
            user_id: Optional user UUID for checking user-specific states.

        Returns:
            Dict with like_count, favorite_count, is_liked, is_favorited.
        """
        like_count = await self.get_like_count(media_id)
        favorite_count = await self.get_favorite_count(media_id)

        is_liked = False
        is_favorited = False

        if user_id:
            is_liked = await self.is_liked(user_id, media_id)
            is_favorited = await self.is_favorited(user_id, media_id)

        return {
            "like_count": like_count,
            "favorite_count": favorite_count,
            "is_liked": is_liked,
            "is_favorited": is_favorited,
        }
