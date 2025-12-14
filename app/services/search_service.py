"""
Search Service.

検索関連のビジネスロジックを提供するサービスクラス。
"""

from datetime import datetime
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.tag import Tag


class SearchService:
    """
    Service for search-related business logic.

    Provides methods for searching media with various filters.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize SearchService.

        Args:
            db: Async database session.
        """
        self.db = db

    async def search_media(
        self,
        keyword: Optional[str] = None,
        tag_ids: Optional[list[UUID]] = None,
        tag_names: Optional[list[str]] = None,
        media_type: Optional[str] = None,
        user_id: Optional[UUID] = None,
        shot_at_from: Optional[datetime] = None,
        shot_at_to: Optional[datetime] = None,
        created_at_from: Optional[datetime] = None,
        created_at_to: Optional[datetime] = None,
        order_by: str = "created_at",
        order_desc: bool = True,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[Sequence[Media], int]:
        """
        Search media with various filters.

        Args:
            keyword: Search keyword (matches title/description).
            tag_ids: Filter by tag IDs (AND condition).
            tag_names: Filter by tag names (AND condition).
            media_type: Filter by media type (image/video/youtube).
            user_id: Filter by user ID.
            shot_at_from: Filter by shot date (from).
            shot_at_to: Filter by shot date (to).
            created_at_from: Filter by created date (from).
            created_at_to: Filter by created date (to).
            order_by: Sort field.
            order_desc: Sort descending.
            skip: Number of records to skip.
            limit: Maximum records to return.

        Returns:
            Tuple of (media list, total count).
        """
        # Build base query
        query = select(Media).options(selectinload(Media.tags))
        count_query = select(func.count(Media.id))

        # Apply filters
        filters = []

        # Keyword search (title or description)
        if keyword:
            keyword_filter = or_(
                Media.title.ilike(f"%{keyword}%"),
                Media.description.ilike(f"%{keyword}%"),
            )
            filters.append(keyword_filter)

        # Media type filter
        if media_type:
            filters.append(Media.type == media_type)

        # User filter
        if user_id:
            filters.append(Media.user_id == user_id)

        # Shot date range filter
        if shot_at_from:
            filters.append(Media.shot_at >= shot_at_from)
        if shot_at_to:
            filters.append(Media.shot_at <= shot_at_to)

        # Created date range filter
        if created_at_from:
            filters.append(Media.created_at >= created_at_from)
        if created_at_to:
            filters.append(Media.created_at <= created_at_to)

        # Apply basic filters
        if filters:
            query = query.where(and_(*filters))
            count_query = count_query.where(and_(*filters))

        # Tag filter by IDs (media must have ALL specified tags)
        if tag_ids:
            for tag_id in tag_ids:
                subquery = (
                    select(MediaTag.media_id)
                    .where(MediaTag.tag_id == tag_id)
                )
                query = query.where(Media.id.in_(subquery))
                count_query = count_query.where(Media.id.in_(subquery))

        # Tag filter by names (media must have ALL specified tags)
        if tag_names:
            for tag_name in tag_names:
                subquery = (
                    select(MediaTag.media_id)
                    .join(Tag, MediaTag.tag_id == Tag.id)
                    .where(Tag.name == tag_name)
                )
                query = query.where(Media.id.in_(subquery))
                count_query = count_query.where(Media.id.in_(subquery))

        # Get total count
        count_result = await self.db.execute(count_query)
        total = count_result.scalar_one()

        # Apply sorting
        order_column = getattr(Media, order_by, Media.created_at)
        if order_desc:
            query = query.order_by(order_column.desc())
        else:
            query = query.order_by(order_column.asc())

        # Apply pagination
        query = query.offset(skip).limit(limit)

        # Execute query
        result = await self.db.execute(query)
        items = result.scalars().unique().all()

        return items, total

    async def search_by_keyword(
        self,
        keyword: str,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[Sequence[Media], int]:
        """
        Simple keyword search.

        Args:
            keyword: Search keyword.
            skip: Number of records to skip.
            limit: Maximum records to return.

        Returns:
            Tuple of (media list, total count).
        """
        return await self.search_media(
            keyword=keyword,
            skip=skip,
            limit=limit,
        )

    async def search_by_tags(
        self,
        tag_ids: list[UUID],
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[Sequence[Media], int]:
        """
        Search by tag IDs.

        Args:
            tag_ids: List of tag UUIDs.
            skip: Number of records to skip.
            limit: Maximum records to return.

        Returns:
            Tuple of (media list, total count).
        """
        return await self.search_media(
            tag_ids=tag_ids,
            skip=skip,
            limit=limit,
        )

    async def search_by_date_range(
        self,
        shot_at_from: Optional[datetime] = None,
        shot_at_to: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[Sequence[Media], int]:
        """
        Search by shot date range.

        Args:
            shot_at_from: Start date.
            shot_at_to: End date.
            skip: Number of records to skip.
            limit: Maximum records to return.

        Returns:
            Tuple of (media list, total count).
        """
        return await self.search_media(
            shot_at_from=shot_at_from,
            shot_at_to=shot_at_to,
            skip=skip,
            limit=limit,
        )

    async def search_by_type(
        self,
        media_type: str,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[Sequence[Media], int]:
        """
        Search by media type.

        Args:
            media_type: Media type (image/video/youtube).
            skip: Number of records to skip.
            limit: Maximum records to return.

        Returns:
            Tuple of (media list, total count).
        """
        return await self.search_media(
            media_type=media_type,
            skip=skip,
            limit=limit,
        )

    async def get_recent_media(
        self,
        limit: int = 20,
    ) -> Sequence[Media]:
        """
        Get recently added media.

        Args:
            limit: Maximum records.

        Returns:
            Sequence of Media objects.
        """
        items, _ = await self.search_media(
            order_by="created_at",
            order_desc=True,
            skip=0,
            limit=limit,
        )
        return items

    async def get_popular_media(
        self,
        limit: int = 20,
    ) -> Sequence[Media]:
        """
        Get popular media by view count.

        Args:
            limit: Maximum records.

        Returns:
            Sequence of Media objects.
        """
        items, _ = await self.search_media(
            order_by="view_count",
            order_desc=True,
            skip=0,
            limit=limit,
        )
        return items

    async def fulltext_search(
        self,
        query: str,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[Sequence[Media], int]:
        """
        Full-text search across title, description, and tags.

        Args:
            query: Search query.
            skip: Number of records to skip.
            limit: Maximum records to return.

        Returns:
            Tuple of (media list, total count).
        """
        # Split query into words
        words = query.strip().split()
        if not words:
            return [], 0

        # Build query with tag matching
        base_query = (
            select(Media)
            .options(selectinload(Media.tags))
            .outerjoin(MediaTag, Media.id == MediaTag.media_id)
            .outerjoin(Tag, MediaTag.tag_id == Tag.id)
        )

        count_query = (
            select(func.count(func.distinct(Media.id)))
            .outerjoin(MediaTag, Media.id == MediaTag.media_id)
            .outerjoin(Tag, MediaTag.tag_id == Tag.id)
        )

        # Build OR conditions for each word
        word_conditions = []
        for word in words:
            word_filter = or_(
                Media.title.ilike(f"%{word}%"),
                Media.description.ilike(f"%{word}%"),
                Tag.name.ilike(f"%{word}%"),
            )
            word_conditions.append(word_filter)

        # All words must match something
        if word_conditions:
            combined_filter = and_(*word_conditions)
            base_query = base_query.where(combined_filter)
            count_query = count_query.where(combined_filter)

        # Get count
        count_result = await self.db.execute(count_query)
        total = count_result.scalar_one()

        # Apply sorting and pagination
        base_query = (
            base_query
            .group_by(Media.id)
            .order_by(Media.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        result = await self.db.execute(base_query)
        items = result.scalars().unique().all()

        return items, total
