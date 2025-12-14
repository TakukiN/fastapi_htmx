"""
Media Repository.

メディアデータへのアクセスを抽象化するリポジトリクラス。
"""

from datetime import datetime
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import func, select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.media import Media
from app.models.tag import Tag


class MediaRepository:
    """
    Repository for Media data access.

    Provides methods for CRUD operations on Media model.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize MediaRepository.

        Args:
            db: Async database session.
        """
        self.db = db

    async def get_by_id(
        self,
        media_id: UUID,
        include_tags: bool = False,
        include_social: bool = False,
    ) -> Optional[Media]:
        """
        Get media by ID.

        Args:
            media_id: Media UUID.
            include_tags: Whether to eagerly load tags.
            include_social: Whether to eagerly load likes and favorites.

        Returns:
            Media if found, None otherwise.
        """
        query = select(Media).where(Media.id == media_id)
        if include_tags:
            query = query.options(selectinload(Media.tags))
        if include_social:
            query = query.options(
                selectinload(Media.likes),
                selectinload(Media.favorites),
            )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_by_user_id(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 50,
        media_type: Optional[str] = None,
    ) -> Sequence[Media]:
        """
        Get all media by user ID.

        Args:
            user_id: User UUID.
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            media_type: Filter by media type (image/video/youtube).

        Returns:
            Sequence of Media objects.
        """
        query = select(Media).where(Media.user_id == user_id)
        if media_type:
            query = query.where(Media.type == media_type)
        query = query.order_by(Media.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 50,
        media_type: Optional[str] = None,
        order_by: str = "created_at",
        order_desc: bool = True,
    ) -> Sequence[Media]:
        """
        Get all media with pagination.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            media_type: Filter by media type (image/video/youtube).
            order_by: Field to order by.
            order_desc: Whether to order descending.

        Returns:
            Sequence of Media objects.
        """
        query = select(Media)
        if media_type:
            query = query.where(Media.type == media_type)

        # Determine order column
        order_column = getattr(Media, order_by, Media.created_at)
        if order_desc:
            query = query.order_by(order_column.desc())
        else:
            query = query.order_by(order_column.asc())

        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def count(
        self,
        user_id: Optional[UUID] = None,
        media_type: Optional[str] = None,
    ) -> int:
        """
        Count total media.

        Args:
            user_id: Filter by user ID.
            media_type: Filter by media type.

        Returns:
            Total media count.
        """
        query = select(func.count(Media.id))
        if user_id:
            query = query.where(Media.user_id == user_id)
        if media_type:
            query = query.where(Media.type == media_type)
        result = await self.db.execute(query)
        return result.scalar_one()

    async def create(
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
            file_path: Server file path (for local files).
            youtube_url: YouTube video URL.
            youtube_video_id: YouTube video ID.
            title: Media title.
            description: Media description.
            thumbnail_path: Thumbnail image path.
            shot_at: Date/time when media was captured.

        Returns:
            Created Media object.
        """
        media = Media(
            user_id=user_id,
            type=media_type,
            file_path=file_path,
            youtube_url=youtube_url,
            youtube_video_id=youtube_video_id,
            title=title,
            description=description,
            thumbnail_path=thumbnail_path,
            shot_at=shot_at,
        )
        self.db.add(media)
        await self.db.flush()
        await self.db.refresh(media)
        return media

    async def create_bulk(
        self,
        medias_data: list[dict],
    ) -> Sequence[Media]:
        """
        Create multiple media at once.

        Args:
            medias_data: List of media data dictionaries.

        Returns:
            Sequence of created Media objects.
        """
        medias = [Media(**data) for data in medias_data]
        self.db.add_all(medias)
        await self.db.flush()
        for media in medias:
            await self.db.refresh(media)
        return medias

    async def update(
        self,
        media_id: UUID,
        **kwargs,
    ) -> Optional[Media]:
        """
        Update media attributes.

        Args:
            media_id: Media UUID.
            **kwargs: Attributes to update.

        Returns:
            Updated Media if found, None otherwise.
        """
        # Remove None values and id
        update_data = {k: v for k, v in kwargs.items() if v is not None and k != "id"}
        if not update_data:
            return await self.get_by_id(media_id)

        await self.db.execute(
            update(Media).where(Media.id == media_id).values(**update_data)
        )
        await self.db.flush()
        return await self.get_by_id(media_id)

    async def delete(self, media_id: UUID) -> bool:
        """
        Delete a media.

        Args:
            media_id: Media UUID.

        Returns:
            True if deleted, False otherwise.
        """
        result = await self.db.execute(
            delete(Media).where(Media.id == media_id)
        )
        await self.db.flush()
        return result.rowcount > 0

    async def increment_view_count(self, media_id: UUID) -> bool:
        """
        Increment view count by 1.

        Args:
            media_id: Media UUID.

        Returns:
            True if updated, False otherwise.
        """
        result = await self.db.execute(
            update(Media)
            .where(Media.id == media_id)
            .values(view_count=Media.view_count + 1)
        )
        await self.db.flush()
        return result.rowcount > 0

    async def get_by_file_path(self, file_path: str) -> Optional[Media]:
        """
        Get media by file path.

        Args:
            file_path: Server file path.

        Returns:
            Media if found, None otherwise.
        """
        result = await self.db.execute(
            select(Media).where(Media.file_path == file_path)
        )
        return result.scalar_one_or_none()

    async def get_by_youtube_video_id(self, video_id: str) -> Optional[Media]:
        """
        Get media by YouTube video ID.

        Args:
            video_id: YouTube video ID.

        Returns:
            Media if found, None otherwise.
        """
        result = await self.db.execute(
            select(Media).where(Media.youtube_video_id == video_id)
        )
        return result.scalar_one_or_none()

    async def exists_by_file_path(self, file_path: str) -> bool:
        """
        Check if file path already exists.

        Args:
            file_path: File path to check.

        Returns:
            True if exists, False otherwise.
        """
        result = await self.db.execute(
            select(func.count(Media.id)).where(Media.file_path == file_path)
        )
        return result.scalar_one() > 0

    async def get_with_tags(
        self,
        skip: int = 0,
        limit: int = 50,
        tag_ids: Optional[list[UUID]] = None,
    ) -> Sequence[Media]:
        """
        Get media with tags eagerly loaded.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            tag_ids: Filter by tag IDs (media must have all specified tags).

        Returns:
            Sequence of Media objects with tags loaded.
        """
        query = select(Media).options(selectinload(Media.tags))

        if tag_ids:
            # Filter media that have all specified tags
            for tag_id in tag_ids:
                query = query.where(
                    Media.tags.any(Tag.id == tag_id)
                )

        query = query.order_by(Media.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().unique().all()

    async def get_popular(
        self,
        skip: int = 0,
        limit: int = 50,
        days: int = 7,
    ) -> Sequence[Media]:
        """
        Get popular media based on view count.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            days: Only consider media created within this many days.

        Returns:
            Sequence of Media objects ordered by view count.
        """
        from datetime import timedelta

        cutoff_date = datetime.utcnow() - timedelta(days=days)
        query = (
            select(Media)
            .where(Media.created_at >= cutoff_date)
            .order_by(Media.view_count.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(query)
        return result.scalars().all()
