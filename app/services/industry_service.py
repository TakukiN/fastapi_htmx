"""
Industry Service.

業界・用途関連のビジネスロジックを提供するサービスクラス。
"""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.exceptions import AlreadyExistsError, NotFoundError
from app.models.industry import Industry
from app.models.media_usage import MediaUsage
from app.models.usage import Usage


class IndustryService:
    """
    Service for industry and usage related business logic.

    Provides methods for industry/usage CRUD operations.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize IndustryService.

        Args:
            db: Async database session.
        """
        self.db = db

    # Industry operations
    async def get_industry(
        self,
        industry_id: UUID,
        include_usages: bool = False,
    ) -> Industry:
        """
        Get industry by ID.

        Args:
            industry_id: Industry UUID.
            include_usages: Whether to include usages.

        Returns:
            Industry object.

        Raises:
            NotFoundError: If industry not found.
        """
        query = select(Industry).where(Industry.id == industry_id)
        if include_usages:
            query = query.options(selectinload(Industry.usages))
        result = await self.db.execute(query)
        industry = result.scalar_one_or_none()
        if not industry:
            raise NotFoundError("業界", str(industry_id))
        return industry

    async def get_industry_list(
        self,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
    ) -> Sequence[Industry]:
        """
        Get list of industries.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            search: Search by industry name.

        Returns:
            Sequence of Industry objects.
        """
        query = select(Industry)
        if search:
            query = query.where(Industry.name.ilike(f"%{search}%"))
        query = query.order_by(Industry.name.asc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_industry_count(self) -> int:
        """
        Get total industry count.

        Returns:
            Total count.
        """
        result = await self.db.execute(select(func.count(Industry.id)))
        return result.scalar_one()

    async def create_industry(
        self,
        name: str,
        description: Optional[str] = None,
    ) -> Industry:
        """
        Create a new industry.

        Args:
            name: Industry name.
            description: Industry description.

        Returns:
            Created Industry object.

        Raises:
            AlreadyExistsError: If industry name already exists.
        """
        # Check for duplicate name
        existing = await self.db.execute(
            select(Industry).where(Industry.name == name)
        )
        if existing.scalar_one_or_none():
            raise AlreadyExistsError("業界", "名前")

        industry = Industry(name=name, description=description)
        self.db.add(industry)
        await self.db.flush()
        await self.db.refresh(industry)
        return industry

    async def update_industry(
        self,
        industry_id: UUID,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Industry:
        """
        Update industry attributes.

        Args:
            industry_id: Industry UUID.
            name: New name.
            description: New description.

        Returns:
            Updated Industry object.

        Raises:
            NotFoundError: If industry not found.
            AlreadyExistsError: If new name already exists.
        """
        industry = await self.get_industry(industry_id)

        if name and name != industry.name:
            existing = await self.db.execute(
                select(Industry).where(Industry.name == name)
            )
            if existing.scalar_one_or_none():
                raise AlreadyExistsError("業界", "名前")
            industry.name = name

        if description is not None:
            industry.description = description

        await self.db.flush()
        await self.db.refresh(industry)
        return industry

    async def delete_industry(self, industry_id: UUID) -> bool:
        """
        Delete an industry.

        Args:
            industry_id: Industry UUID.

        Returns:
            True if deleted.

        Raises:
            NotFoundError: If industry not found.
        """
        await self.get_industry(industry_id)
        result = await self.db.execute(
            delete(Industry).where(Industry.id == industry_id)
        )
        await self.db.flush()
        return result.rowcount > 0

    # Usage operations
    async def get_usage(
        self,
        usage_id: UUID,
        include_industry: bool = False,
        include_medias: bool = False,
    ) -> Usage:
        """
        Get usage by ID.

        Args:
            usage_id: Usage UUID.
            include_industry: Whether to include industry.
            include_medias: Whether to include medias.

        Returns:
            Usage object.

        Raises:
            NotFoundError: If usage not found.
        """
        query = select(Usage).where(Usage.id == usage_id)
        if include_industry:
            query = query.options(selectinload(Usage.industry))
        if include_medias:
            query = query.options(selectinload(Usage.medias))
        result = await self.db.execute(query)
        usage = result.scalar_one_or_none()
        if not usage:
            raise NotFoundError("用途", str(usage_id))
        return usage

    async def get_usages_by_industry(
        self,
        industry_id: UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> Sequence[Usage]:
        """
        Get usages by industry ID.

        Args:
            industry_id: Industry UUID.
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            Sequence of Usage objects.

        Raises:
            NotFoundError: If industry not found.
        """
        await self.get_industry(industry_id)
        query = (
            select(Usage)
            .where(Usage.industry_id == industry_id)
            .order_by(Usage.name.asc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_all_usages(
        self,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
        industry_id: Optional[UUID] = None,
    ) -> Sequence[Usage]:
        """
        Get all usages.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            search: Search by usage name.
            industry_id: Filter by industry ID.

        Returns:
            Sequence of Usage objects.
        """
        query = select(Usage).options(selectinload(Usage.industry))
        if search:
            query = query.where(Usage.name.ilike(f"%{search}%"))
        if industry_id:
            query = query.where(Usage.industry_id == industry_id)
        query = query.order_by(Usage.name.asc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_usage_count(self, industry_id: Optional[UUID] = None) -> int:
        """
        Get total usage count.

        Args:
            industry_id: Filter by industry ID.

        Returns:
            Total count.
        """
        query = select(func.count(Usage.id))
        if industry_id:
            query = query.where(Usage.industry_id == industry_id)
        result = await self.db.execute(query)
        return result.scalar_one()

    async def create_usage(
        self,
        industry_id: UUID,
        name: str,
        description: Optional[str] = None,
    ) -> Usage:
        """
        Create a new usage under an industry.

        Args:
            industry_id: Parent industry UUID.
            name: Usage name.
            description: Usage description.

        Returns:
            Created Usage object.

        Raises:
            NotFoundError: If industry not found.
        """
        await self.get_industry(industry_id)

        usage = Usage(
            industry_id=industry_id,
            name=name,
            description=description,
        )
        self.db.add(usage)
        await self.db.flush()
        await self.db.refresh(usage)
        return usage

    async def update_usage(
        self,
        usage_id: UUID,
        name: Optional[str] = None,
        description: Optional[str] = None,
        industry_id: Optional[UUID] = None,
    ) -> Usage:
        """
        Update usage attributes.

        Args:
            usage_id: Usage UUID.
            name: New name.
            description: New description.
            industry_id: New industry ID.

        Returns:
            Updated Usage object.

        Raises:
            NotFoundError: If usage or industry not found.
        """
        usage = await self.get_usage(usage_id)

        if name:
            usage.name = name
        if description is not None:
            usage.description = description
        if industry_id:
            await self.get_industry(industry_id)
            usage.industry_id = industry_id

        await self.db.flush()
        await self.db.refresh(usage)
        return usage

    async def delete_usage(self, usage_id: UUID) -> bool:
        """
        Delete a usage.

        Args:
            usage_id: Usage UUID.

        Returns:
            True if deleted.

        Raises:
            NotFoundError: If usage not found.
        """
        await self.get_usage(usage_id)
        result = await self.db.execute(
            delete(Usage).where(Usage.id == usage_id)
        )
        await self.db.flush()
        return result.rowcount > 0

    # Media-Usage association operations
    async def add_media_to_usage(self, usage_id: UUID, media_id: UUID) -> bool:
        """
        Associate a media with a usage.

        Args:
            usage_id: Usage UUID.
            media_id: Media UUID.

        Returns:
            True if association created.

        Raises:
            NotFoundError: If usage not found.
            AlreadyExistsError: If association already exists.
        """
        await self.get_usage(usage_id)

        existing = await self.db.execute(
            select(MediaUsage).where(
                MediaUsage.usage_id == usage_id,
                MediaUsage.media_id == media_id,
            )
        )
        if existing.scalar_one_or_none():
            raise AlreadyExistsError("メディア紐づけ", "用途")

        association = MediaUsage(usage_id=usage_id, media_id=media_id)
        self.db.add(association)
        await self.db.flush()
        return True

    async def remove_media_from_usage(self, usage_id: UUID, media_id: UUID) -> bool:
        """
        Remove media association from a usage.

        Args:
            usage_id: Usage UUID.
            media_id: Media UUID.

        Returns:
            True if association removed.

        Raises:
            NotFoundError: If usage or association not found.
        """
        await self.get_usage(usage_id)

        result = await self.db.execute(
            delete(MediaUsage).where(
                MediaUsage.usage_id == usage_id,
                MediaUsage.media_id == media_id,
            )
        )
        await self.db.flush()
        if result.rowcount == 0:
            raise NotFoundError("メディア紐づけ", str(media_id))
        return True
