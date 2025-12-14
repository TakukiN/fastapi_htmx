"""
Tag Service.

タグ関連のビジネスロジックを提供するサービスクラス。
"""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AlreadyExistsError, NotFoundError, ValidationError
from app.models.tag import Tag
from app.repositories.tag_repository import TagRepository


# Maximum tags per media
MAX_TAGS_PER_MEDIA = 20


class TagService:
    """
    Service for tag-related business logic.

    Provides methods for tag CRUD operations with business rules.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize TagService.

        Args:
            db: Async database session.
        """
        self.db = db
        self.tag_repository = TagRepository(db)

    async def get_tag(self, tag_id: UUID) -> Tag:
        """
        Get tag by ID.

        Args:
            tag_id: Tag UUID.

        Returns:
            Tag object.

        Raises:
            NotFoundError: If tag not found.
        """
        tag = await self.tag_repository.get_by_id(tag_id)
        if not tag:
            raise NotFoundError("タグ", str(tag_id))
        return tag

    async def get_tag_by_name(self, name: str) -> Optional[Tag]:
        """
        Get tag by name.

        Args:
            name: Tag name.

        Returns:
            Tag if found, None otherwise.
        """
        return await self.tag_repository.get_by_name(name)

    async def get_tag_list(
        self,
        skip: int = 0,
        limit: int = 100,
        include_auto: bool = True,
    ) -> Sequence[Tag]:
        """
        Get list of tags.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records.
            include_auto: Include auto-generated tags.

        Returns:
            Sequence of Tag objects.
        """
        return await self.tag_repository.get_all(
            skip=skip,
            limit=limit,
            include_auto=include_auto,
        )

    async def get_tag_count(self, include_auto: bool = True) -> int:
        """
        Get total tag count.

        Args:
            include_auto: Include auto-generated tags.

        Returns:
            Total count.
        """
        return await self.tag_repository.count(include_auto=include_auto)

    async def create_tag(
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

        Raises:
            AlreadyExistsError: If tag name already exists.
            ValidationError: If tag name is invalid.
        """
        # Validate tag name
        name = name.strip()
        if not name:
            raise ValidationError("タグ名は必須です")
        if len(name) > 50:
            raise ValidationError("タグ名は50文字以内で入力してください")

        # Check for duplicate
        if await self.tag_repository.exists_by_name(name):
            raise AlreadyExistsError("タグ", "name")

        return await self.tag_repository.create(
            name=name,
            is_auto=is_auto,
            glossary_id=glossary_id,
        )

    async def update_tag(
        self,
        tag_id: UUID,
        name: Optional[str] = None,
        glossary_id: Optional[UUID] = None,
    ) -> Tag:
        """
        Update tag.

        Args:
            tag_id: Tag UUID.
            name: New tag name.
            glossary_id: New glossary reference.

        Returns:
            Updated Tag object.

        Raises:
            NotFoundError: If tag not found.
            AlreadyExistsError: If new name already exists.
            ValidationError: If tag name is invalid.
        """
        # Check tag exists
        existing_tag = await self.get_tag(tag_id)

        # Validate new name if provided
        if name is not None:
            name = name.strip()
            if not name:
                raise ValidationError("タグ名は必須です")
            if len(name) > 50:
                raise ValidationError("タグ名は50文字以内で入力してください")

            # Check for duplicate (excluding current tag)
            other_tag = await self.tag_repository.get_by_name(name)
            if other_tag and other_tag.id != tag_id:
                raise AlreadyExistsError("タグ", "name")

        updated_tag = await self.tag_repository.update(
            tag_id=tag_id,
            name=name,
            glossary_id=glossary_id,
        )
        if not updated_tag:
            raise NotFoundError("タグ", str(tag_id))

        return updated_tag

    async def delete_tag(self, tag_id: UUID) -> bool:
        """
        Delete a tag.

        Args:
            tag_id: Tag UUID.

        Returns:
            True if deleted.

        Raises:
            NotFoundError: If tag not found.
        """
        # Check tag exists
        await self.get_tag(tag_id)

        return await self.tag_repository.delete(tag_id)

    async def add_tag_to_media(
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

        Raises:
            NotFoundError: If tag not found.
            ValidationError: If media has too many tags.
        """
        # Check tag exists
        await self.get_tag(tag_id)

        # Check tag limit
        current_count = await self.tag_repository.count_media_tags(media_id)
        if current_count >= MAX_TAGS_PER_MEDIA:
            raise ValidationError(
                f"1つのメディアに付けられるタグは最大{MAX_TAGS_PER_MEDIA}個です"
            )

        return await self.tag_repository.add_to_media(media_id, tag_id)

    async def add_tags_to_media(
        self,
        media_id: UUID,
        tag_names: list[str],
        is_auto: bool = False,
    ) -> list[Tag]:
        """
        Add multiple tags to media by name.

        Creates tags if they don't exist.

        Args:
            media_id: Media UUID.
            tag_names: List of tag names.
            is_auto: Whether tags are auto-generated.

        Returns:
            List of added Tag objects.

        Raises:
            ValidationError: If too many tags.
        """
        # Check tag limit
        current_count = await self.tag_repository.count_media_tags(media_id)
        if current_count + len(tag_names) > MAX_TAGS_PER_MEDIA:
            raise ValidationError(
                f"1つのメディアに付けられるタグは最大{MAX_TAGS_PER_MEDIA}個です"
            )

        added_tags = []
        for name in tag_names:
            name = name.strip()
            if not name or len(name) > 50:
                continue

            # Get or create tag
            tag = await self.tag_repository.get_or_create(name=name, is_auto=is_auto)

            # Add to media
            await self.tag_repository.add_to_media(media_id, tag.id)
            added_tags.append(tag)

        return added_tags

    async def remove_tag_from_media(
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
        return await self.tag_repository.remove_from_media(media_id, tag_id)

    async def get_media_tags(self, media_id: UUID) -> Sequence[Tag]:
        """
        Get all tags for a media.

        Args:
            media_id: Media UUID.

        Returns:
            Sequence of Tag objects.
        """
        return await self.tag_repository.get_media_tags(media_id)

    async def suggest_tags(
        self,
        query: str,
        limit: int = 10,
    ) -> Sequence[Tag]:
        """
        Suggest tags based on query prefix.

        Args:
            query: Search query.
            limit: Maximum suggestions.

        Returns:
            Sequence of matching Tag objects.
        """
        if not query or len(query) < 1:
            # Return popular tags if no query
            return await self.tag_repository.get_popular(limit=limit)

        return await self.tag_repository.search_by_prefix(query, limit=limit)

    async def get_popular_tags(self, limit: int = 20) -> Sequence[Tag]:
        """
        Get most popular tags.

        Args:
            limit: Maximum number of tags.

        Returns:
            Sequence of Tag objects.
        """
        return await self.tag_repository.get_popular(limit=limit)
