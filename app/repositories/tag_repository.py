"""
Tag Repository.

タグデータへのアクセスを抽象化するリポジトリクラス。
"""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media_tag import MediaTag
from app.models.tag import Tag


class TagRepository:
    """
    Repository for Tag data access.

    Provides methods for CRUD operations on Tag model.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize TagRepository.

        Args:
            db: Async database session.
        """
        self.db = db

    async def get_by_id(self, tag_id: UUID) -> Optional[Tag]:
        """
        Get tag by ID.

        Args:
            tag_id: Tag UUID.

        Returns:
            Tag if found, None otherwise.
        """
        result = await self.db.execute(
            select(Tag).where(Tag.id == tag_id)
        )
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str) -> Optional[Tag]:
        """
        Get tag by name.

        Args:
            name: Tag name.

        Returns:
            Tag if found, None otherwise.
        """
        result = await self.db.execute(
            select(Tag).where(Tag.name == name)
        )
        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        include_auto: bool = True,
    ) -> Sequence[Tag]:
        """
        Get all tags with pagination.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records.
            include_auto: Include auto-generated tags.

        Returns:
            Sequence of Tag objects.
        """
        query = select(Tag)
        if not include_auto:
            query = query.where(Tag.is_auto.is_(False))
        query = query.order_by(Tag.name).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def count(self, include_auto: bool = True) -> int:
        """
        Count total tags.

        Args:
            include_auto: Include auto-generated tags.

        Returns:
            Total tag count.
        """
        query = select(func.count(Tag.id))
        if not include_auto:
            query = query.where(Tag.is_auto.is_(False))
        result = await self.db.execute(query)
        return result.scalar_one()

    async def create(
        self,
        name: str,
        is_auto: bool = False,
        glossary_id: Optional[UUID] = None,
    ) -> Tag:
        """
        Create a new tag.

        Args:
            name: Tag name.
            is_auto: Whether tag is auto-generated.
            glossary_id: Optional glossary reference.

        Returns:
            Created Tag object.
        """
        tag = Tag(
            name=name,
            is_auto=is_auto,
            glossary_id=glossary_id,
        )
        self.db.add(tag)
        await self.db.flush()
        await self.db.refresh(tag)
        return tag

    async def update(
        self,
        tag_id: UUID,
        name: Optional[str] = None,
        glossary_id: Optional[UUID] = None,
    ) -> Optional[Tag]:
        """
        Update tag.

        Args:
            tag_id: Tag UUID.
            name: New tag name.
            glossary_id: New glossary reference.

        Returns:
            Updated Tag if found, None otherwise.
        """
        tag = await self.get_by_id(tag_id)
        if not tag:
            return None

        if name is not None:
            tag.name = name
        if glossary_id is not None:
            tag.glossary_id = glossary_id

        await self.db.flush()
        await self.db.refresh(tag)
        return tag

    async def delete(self, tag_id: UUID) -> bool:
        """
        Delete a tag.

        Args:
            tag_id: Tag UUID.

        Returns:
            True if deleted, False otherwise.
        """
        result = await self.db.execute(
            delete(Tag).where(Tag.id == tag_id)
        )
        await self.db.flush()
        return result.rowcount > 0

    async def exists_by_name(self, name: str) -> bool:
        """
        Check if tag name exists.

        Args:
            name: Tag name.

        Returns:
            True if exists, False otherwise.
        """
        result = await self.db.execute(
            select(func.count(Tag.id)).where(Tag.name == name)
        )
        return result.scalar_one() > 0

    async def get_or_create(
        self,
        name: str,
        is_auto: bool = False,
    ) -> Tag:
        """
        Get existing tag or create new one.

        Args:
            name: Tag name.
            is_auto: Whether tag is auto-generated (for new tags).

        Returns:
            Tag object.
        """
        tag = await self.get_by_name(name)
        if tag:
            return tag
        return await self.create(name=name, is_auto=is_auto)

    async def search_by_prefix(
        self,
        prefix: str,
        limit: int = 10,
    ) -> Sequence[Tag]:
        """
        Search tags by name prefix (for autocomplete).

        Args:
            prefix: Name prefix to search.
            limit: Maximum results.

        Returns:
            Sequence of matching Tag objects.
        """
        result = await self.db.execute(
            select(Tag)
            .where(Tag.name.ilike(f"{prefix}%"))
            .order_by(Tag.name)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_popular(
        self,
        limit: int = 20,
    ) -> Sequence[Tag]:
        """
        Get most popular tags by media count.

        Args:
            limit: Maximum number of tags.

        Returns:
            Sequence of Tag objects with media counts.
        """
        result = await self.db.execute(
            select(Tag)
            .join(MediaTag, Tag.id == MediaTag.tag_id)
            .group_by(Tag.id)
            .order_by(func.count(MediaTag.media_id).desc())
            .limit(limit)
        )
        return result.scalars().all()

    async def add_to_media(
        self,
        media_id: UUID,
        tag_id: UUID,
    ) -> bool:
        """
        Add tag to media.

        Args:
            media_id: Media UUID.
            tag_id: Tag UUID.

        Returns:
            True if added, False if already exists.
        """
        # Check if already exists
        result = await self.db.execute(
            select(MediaTag).where(
                MediaTag.media_id == media_id,
                MediaTag.tag_id == tag_id,
            )
        )
        if result.scalar_one_or_none():
            return False

        media_tag = MediaTag(media_id=media_id, tag_id=tag_id)
        self.db.add(media_tag)
        await self.db.flush()
        return True

    async def remove_from_media(
        self,
        media_id: UUID,
        tag_id: UUID,
    ) -> bool:
        """
        Remove tag from media.

        Args:
            media_id: Media UUID.
            tag_id: Tag UUID.

        Returns:
            True if removed, False if not found.
        """
        result = await self.db.execute(
            delete(MediaTag).where(
                MediaTag.media_id == media_id,
                MediaTag.tag_id == tag_id,
            )
        )
        await self.db.flush()
        return result.rowcount > 0

    async def get_media_tags(self, media_id: UUID) -> Sequence[Tag]:
        """
        Get all tags for a media.

        Args:
            media_id: Media UUID.

        Returns:
            Sequence of Tag objects.
        """
        result = await self.db.execute(
            select(Tag)
            .join(MediaTag, Tag.id == MediaTag.tag_id)
            .where(MediaTag.media_id == media_id)
            .order_by(Tag.name)
        )
        return result.scalars().all()

    async def count_media_tags(self, media_id: UUID) -> int:
        """
        Count tags for a media.

        Args:
            media_id: Media UUID.

        Returns:
            Tag count.
        """
        result = await self.db.execute(
            select(func.count(MediaTag.tag_id)).where(
                MediaTag.media_id == media_id
            )
        )
        return result.scalar_one()
