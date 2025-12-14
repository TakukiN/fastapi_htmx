"""
Company Repository.

会社データへのアクセスを抽象化するリポジトリクラス。
"""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.company import Company
from app.models.company_location import CompanyLocation
from app.models.media_company import MediaCompany


class CompanyRepository:
    """
    Repository for Company data access.

    Provides methods for CRUD operations on Company model.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize CompanyRepository.

        Args:
            db: Async database session.
        """
        self.db = db

    async def get_by_id(
        self,
        company_id: UUID,
        include_locations: bool = False,
        include_medias: bool = False,
    ) -> Optional[Company]:
        """
        Get company by ID.

        Args:
            company_id: Company UUID.
            include_locations: Whether to eagerly load locations.
            include_medias: Whether to eagerly load medias.

        Returns:
            Company if found, None otherwise.
        """
        query = select(Company).where(Company.id == company_id)
        if include_locations:
            query = query.options(selectinload(Company.locations))
        if include_medias:
            query = query.options(selectinload(Company.medias))
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 50,
        company_type: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Sequence[Company]:
        """
        Get all companies with pagination.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            company_type: Filter by company type (competitor/customer/own).
            search: Search by company name.

        Returns:
            Sequence of Company objects.
        """
        query = select(Company)
        if company_type:
            query = query.where(Company.type == company_type)
        if search:
            query = query.where(Company.name.ilike(f"%{search}%"))
        query = query.order_by(Company.name.asc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_by_type(
        self,
        company_type: str,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
    ) -> Sequence[Company]:
        """
        Get companies by type.

        Args:
            company_type: Company type (competitor/customer/own).
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            search: Search by company name.

        Returns:
            Sequence of Company objects.
        """
        query = select(Company).where(Company.type == company_type)
        if search:
            query = query.where(Company.name.ilike(f"%{search}%"))
        query = query.order_by(Company.name.asc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_own_company(self) -> Optional[Company]:
        """
        Get own company.

        Returns:
            Own company if exists, None otherwise.
        """
        query = (
            select(Company)
            .where(Company.type == "own")
            .options(selectinload(Company.locations))
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def count(
        self,
        company_type: Optional[str] = None,
        search: Optional[str] = None,
    ) -> int:
        """
        Count total companies.

        Args:
            company_type: Filter by company type.
            search: Search by company name.

        Returns:
            Total company count.
        """
        query = select(func.count(Company.id))
        if company_type:
            query = query.where(Company.type == company_type)
        if search:
            query = query.where(Company.name.ilike(f"%{search}%"))
        result = await self.db.execute(query)
        return result.scalar_one()

    async def create(
        self,
        name: str,
        company_type: str,
        url: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Company:
        """
        Create a new company.

        Args:
            name: Company name.
            company_type: Company type (competitor/customer/own).
            url: Company URL.
            description: Company description.

        Returns:
            Created Company object.
        """
        company = Company(
            name=name,
            type=company_type,
            url=url,
            description=description,
        )
        self.db.add(company)
        await self.db.flush()
        await self.db.refresh(company)
        return company

    async def update(
        self,
        company_id: UUID,
        **kwargs,
    ) -> Optional[Company]:
        """
        Update company attributes.

        Args:
            company_id: Company UUID.
            **kwargs: Attributes to update.

        Returns:
            Updated Company if found, None otherwise.
        """
        update_data = {k: v for k, v in kwargs.items() if v is not None and k != "id"}
        if not update_data:
            return await self.get_by_id(company_id)

        await self.db.execute(
            update(Company).where(Company.id == company_id).values(**update_data)
        )
        await self.db.flush()
        return await self.get_by_id(company_id)

    async def delete(self, company_id: UUID) -> bool:
        """
        Delete a company.

        Args:
            company_id: Company UUID.

        Returns:
            True if deleted, False otherwise.
        """
        result = await self.db.execute(
            delete(Company).where(Company.id == company_id)
        )
        await self.db.flush()
        return result.rowcount > 0

    async def get_by_name(self, name: str) -> Optional[Company]:
        """
        Get company by name.

        Args:
            name: Company name.

        Returns:
            Company if found, None otherwise.
        """
        result = await self.db.execute(
            select(Company).where(Company.name == name)
        )
        return result.scalar_one_or_none()

    async def exists_by_name(self, name: str) -> bool:
        """
        Check if company name already exists.

        Args:
            name: Company name to check.

        Returns:
            True if exists, False otherwise.
        """
        result = await self.db.execute(
            select(func.count(Company.id)).where(Company.name == name)
        )
        return result.scalar_one() > 0

    # Location operations
    async def add_location(
        self,
        company_id: UUID,
        address: Optional[str] = None,
        google_map_url: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        is_primary: bool = False,
    ) -> CompanyLocation:
        """
        Add a location to a company.

        Args:
            company_id: Company UUID.
            address: Location address.
            google_map_url: Google Map URL.
            latitude: Latitude coordinate.
            longitude: Longitude coordinate.
            is_primary: Whether this is the primary location.

        Returns:
            Created CompanyLocation object.
        """
        # If this is primary, reset other locations
        if is_primary:
            await self.db.execute(
                update(CompanyLocation)
                .where(CompanyLocation.company_id == company_id)
                .values(is_primary=False)
            )

        location = CompanyLocation(
            company_id=company_id,
            address=address,
            google_map_url=google_map_url,
            latitude=latitude,
            longitude=longitude,
            is_primary=is_primary,
        )
        self.db.add(location)
        await self.db.flush()
        await self.db.refresh(location)
        return location

    async def get_locations(self, company_id: UUID) -> Sequence[CompanyLocation]:
        """
        Get all locations for a company.

        Args:
            company_id: Company UUID.

        Returns:
            Sequence of CompanyLocation objects.
        """
        result = await self.db.execute(
            select(CompanyLocation)
            .where(CompanyLocation.company_id == company_id)
            .order_by(CompanyLocation.is_primary.desc())
        )
        return result.scalars().all()

    async def update_location(
        self,
        location_id: UUID,
        **kwargs,
    ) -> Optional[CompanyLocation]:
        """
        Update a company location.

        Args:
            location_id: Location UUID.
            **kwargs: Attributes to update.

        Returns:
            Updated CompanyLocation if found, None otherwise.
        """
        update_data = {k: v for k, v in kwargs.items() if v is not None and k != "id"}
        if not update_data:
            result = await self.db.execute(
                select(CompanyLocation).where(CompanyLocation.id == location_id)
            )
            return result.scalar_one_or_none()

        await self.db.execute(
            update(CompanyLocation)
            .where(CompanyLocation.id == location_id)
            .values(**update_data)
        )
        await self.db.flush()
        result = await self.db.execute(
            select(CompanyLocation).where(CompanyLocation.id == location_id)
        )
        return result.scalar_one_or_none()

    async def delete_location(self, location_id: UUID) -> bool:
        """
        Delete a company location.

        Args:
            location_id: Location UUID.

        Returns:
            True if deleted, False otherwise.
        """
        result = await self.db.execute(
            delete(CompanyLocation).where(CompanyLocation.id == location_id)
        )
        await self.db.flush()
        return result.rowcount > 0

    # Media association operations
    async def add_media(self, company_id: UUID, media_id: UUID) -> bool:
        """
        Associate a media with a company.

        Args:
            company_id: Company UUID.
            media_id: Media UUID.

        Returns:
            True if association created, False if already exists.
        """
        # Check if association already exists
        existing = await self.db.execute(
            select(MediaCompany).where(
                MediaCompany.company_id == company_id,
                MediaCompany.media_id == media_id,
            )
        )
        if existing.scalar_one_or_none():
            return False

        association = MediaCompany(company_id=company_id, media_id=media_id)
        self.db.add(association)
        await self.db.flush()
        return True

    async def remove_media(self, company_id: UUID, media_id: UUID) -> bool:
        """
        Remove media association from a company.

        Args:
            company_id: Company UUID.
            media_id: Media UUID.

        Returns:
            True if association removed, False otherwise.
        """
        result = await self.db.execute(
            delete(MediaCompany).where(
                MediaCompany.company_id == company_id,
                MediaCompany.media_id == media_id,
            )
        )
        await self.db.flush()
        return result.rowcount > 0

    async def get_with_locations(
        self,
        skip: int = 0,
        limit: int = 50,
        company_type: Optional[str] = None,
    ) -> Sequence[Company]:
        """
        Get companies with locations eagerly loaded.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            company_type: Filter by company type.

        Returns:
            Sequence of Company objects with locations loaded.
        """
        query = select(Company).options(selectinload(Company.locations))
        if company_type:
            query = query.where(Company.type == company_type)
        query = query.order_by(Company.name.asc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().unique().all()
