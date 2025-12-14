"""
Media Service.

メディア関連のビジネスロジックを提供するサービスクラス。
"""

from datetime import datetime
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ForbiddenError, NotFoundError, AlreadyExistsError
from app.models.media import Media
from app.repositories.media_repository import MediaRepository


class MediaService:
    """
    Service for media-related business logic.

    Provides methods for media CRUD operations with business rules.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize MediaService.

        Args:
            db: Async database session.
        """
        self.db = db
        self.media_repository = MediaRepository(db)

    async def get_media(
        self,
        media_id: UUID,
        include_tags: bool = False,
        include_social: bool = False,
    ) -> Media:
        """
        Get media by ID.

        Args:
            media_id: Media UUID.
            include_tags: Whether to include tags.
            include_social: Whether to include likes and favorites.

        Returns:
            Media object.

        Raises:
            NotFoundError: If media not found.
        """
        media = await self.media_repository.get_by_id(
            media_id,
            include_tags=include_tags,
            include_social=include_social,
        )
        if not media:
            raise NotFoundError("メディア", str(media_id))
        return media

    async def get_media_list(
        self,
        skip: int = 0,
        limit: int = 50,
        media_type: Optional[str] = None,
        user_id: Optional[UUID] = None,
        order_by: str = "created_at",
        order_desc: bool = True,
    ) -> Sequence[Media]:
        """
        Get list of media with filters.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            media_type: Filter by media type.
            user_id: Filter by user ID.
            order_by: Field to order by.
            order_desc: Whether to order descending.

        Returns:
            Sequence of Media objects.
        """
        if user_id:
            return await self.media_repository.get_by_user_id(
                user_id=user_id,
                skip=skip,
                limit=limit,
                media_type=media_type,
            )
        return await self.media_repository.get_all(
            skip=skip,
            limit=limit,
            media_type=media_type,
            order_by=order_by,
            order_desc=order_desc,
        )

    async def get_media_count(
        self,
        user_id: Optional[UUID] = None,
        media_type: Optional[str] = None,
    ) -> int:
        """
        Get total media count.

        Args:
            user_id: Filter by user ID.
            media_type: Filter by media type.

        Returns:
            Total count.
        """
        return await self.media_repository.count(
            user_id=user_id,
            media_type=media_type,
        )

    async def create_media(
        self,
        user_id: UUID,
        media_type: str,
        file_path: Optional[str] = None,
        youtube_url: Optional[str] = None,
        youtube_video_id: Optional[str] = None,
        title: Optional[str] = None,
        description: Optional[str] = None,
        thumbnail_path: Optional[str] = None,
        shot_at: Optional[datetime] = None,
    ) -> Media:
        """
        Create a new media.

        Args:
            user_id: Owner user ID.
            media_type: Media type (image/video/youtube).
            file_path: Server file path.
            youtube_url: YouTube video URL.
            youtube_video_id: YouTube video ID.
            title: Media title.
            description: Media description.
            thumbnail_path: Thumbnail path.
            shot_at: Shot date/time.

        Returns:
            Created Media object.

        Raises:
            AlreadyExistsError: If file path already registered.
        """
        # Check for duplicate file path
        if file_path:
            if await self.media_repository.exists_by_file_path(file_path):
                raise AlreadyExistsError("メディア", "ファイルパス")

        return await self.media_repository.create(
            user_id=user_id,
            media_type=media_type,
            file_path=file_path,
            youtube_url=youtube_url,
            youtube_video_id=youtube_video_id,
            title=title,
            description=description,
            thumbnail_path=thumbnail_path,
            shot_at=shot_at,
        )

    async def create_media_bulk(
        self,
        user_id: UUID,
        medias_data: list[dict],
    ) -> Sequence[Media]:
        """
        Create multiple media at once.

        Args:
            user_id: Owner user ID.
            medias_data: List of media data dictionaries.

        Returns:
            Sequence of created Media objects.
        """
        # Add user_id to each media data
        for data in medias_data:
            data["user_id"] = user_id

        return await self.media_repository.create_bulk(medias_data)

    async def update_media(
        self,
        media_id: UUID,
        current_user_id: UUID,
        is_admin: bool = False,
        title: Optional[str] = None,
        description: Optional[str] = None,
        shot_at: Optional[datetime] = None,
    ) -> Media:
        """
        Update media attributes.

        Args:
            media_id: Media UUID.
            current_user_id: Current user's ID.
            is_admin: Whether current user is admin.
            title: New title.
            description: New description.
            shot_at: New shot date/time.

        Returns:
            Updated Media object.

        Raises:
            NotFoundError: If media not found.
            ForbiddenError: If user doesn't have permission.
        """
        media = await self.get_media(media_id)

        # Check permission: owner or admin
        if media.user_id != current_user_id and not is_admin:
            raise ForbiddenError("このメディアを編集する権限がありません")

        updated_media = await self.media_repository.update(
            media_id=media_id,
            title=title,
            description=description,
            shot_at=shot_at,
        )
        if not updated_media:
            raise NotFoundError("メディア", str(media_id))
        return updated_media

    async def delete_media(
        self,
        media_id: UUID,
        current_user_id: UUID,
        is_admin: bool = False,
    ) -> bool:
        """
        Delete a media.

        Args:
            media_id: Media UUID.
            current_user_id: Current user's ID.
            is_admin: Whether current user is admin.

        Returns:
            True if deleted.

        Raises:
            NotFoundError: If media not found.
            ForbiddenError: If user doesn't have permission.
        """
        media = await self.get_media(media_id)

        # Check permission: owner or admin
        if media.user_id != current_user_id and not is_admin:
            raise ForbiddenError("このメディアを削除する権限がありません")

        return await self.media_repository.delete(media_id)

    async def increment_view_count(
        self,
        media_id: UUID,
    ) -> bool:
        """
        Increment media view count.

        Args:
            media_id: Media UUID.

        Returns:
            True if incremented.
        """
        return await self.media_repository.increment_view_count(media_id)

    async def get_popular_media(
        self,
        skip: int = 0,
        limit: int = 50,
        days: int = 7,
    ) -> Sequence[Media]:
        """
        Get popular media by view count.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records.
            days: Only consider media from last N days.

        Returns:
            Sequence of Media objects.
        """
        return await self.media_repository.get_popular(
            skip=skip,
            limit=limit,
            days=days,
        )

    async def get_media_by_file_path(self, file_path: str) -> Optional[Media]:
        """
        Get media by file path.

        Args:
            file_path: Server file path.

        Returns:
            Media if found, None otherwise.
        """
        return await self.media_repository.get_by_file_path(file_path)

    async def get_media_by_youtube_id(self, video_id: str) -> Optional[Media]:
        """
        Get media by YouTube video ID.

        Args:
            video_id: YouTube video ID.

        Returns:
            Media if found, None otherwise.
        """
        return await self.media_repository.get_by_youtube_video_id(video_id)

    async def get_media_with_tags(
        self,
        skip: int = 0,
        limit: int = 50,
        tag_ids: Optional[list[UUID]] = None,
    ) -> Sequence[Media]:
        """
        Get media with tags loaded.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records.
            tag_ids: Filter by tag IDs.

        Returns:
            Sequence of Media objects with tags.
        """
        return await self.media_repository.get_with_tags(
            skip=skip,
            limit=limit,
            tag_ids=tag_ids,
        )
