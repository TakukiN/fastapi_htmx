"""
Company Service.

会社関連のビジネスロジックを提供するサービスクラス。
"""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AlreadyExistsError, NotFoundError, ValidationError
from app.models.company import Company
from app.models.company_location import CompanyLocation
from app.repositories.company_repository import CompanyRepository


class CompanyService:
    """
    Service for company-related business logic.

    Provides methods for company CRUD operations with business rules.
    """

    VALID_COMPANY_TYPES = ("competitor", "customer", "own")

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize CompanyService.

        Args:
            db: Async database session.
        """
        self.db = db
        self.company_repository = CompanyRepository(db)

    def _validate_company_type(self, company_type: str) -> None:
        """
        Validate company type.

        Args:
            company_type: Company type to validate.

        Raises:
            ValidationError: If company type is invalid.
        """
        if company_type not in self.VALID_COMPANY_TYPES:
            raise ValidationError(
                f"会社種別は {', '.join(self.VALID_COMPANY_TYPES)} のいずれかである必要があります"
            )

    async def get_company(
        self,
        company_id: UUID,
        include_locations: bool = False,
        include_medias: bool = False,
    ) -> Company:
        """
        Get company by ID.

        Args:
            company_id: Company UUID.
            include_locations: Whether to include locations.
            include_medias: Whether to include medias.

        Returns:
            Company object.

        Raises:
            NotFoundError: If company not found.
        """
        company = await self.company_repository.get_by_id(
            company_id,
            include_locations=include_locations,
            include_medias=include_medias,
        )
        if not company:
            raise NotFoundError("会社", str(company_id))
        return company

    async def get_company_list(
        self,
        skip: int = 0,
        limit: int = 50,
        company_type: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Sequence[Company]:
        """
        Get list of companies with filters.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            company_type: Filter by company type.
            search: Search by company name.

        Returns:
            Sequence of Company objects.

        Raises:
            ValidationError: If company type is invalid.
        """
        if company_type:
            self._validate_company_type(company_type)

        return await self.company_repository.get_all(
            skip=skip,
            limit=limit,
            company_type=company_type,
            search=search,
        )

    async def get_competitors(
        self,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
    ) -> Sequence[Company]:
        """
        Get list of competitor companies.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            search: Search by company name.

        Returns:
            Sequence of competitor Company objects.
        """
        return await self.company_repository.get_by_type(
            company_type="competitor",
            skip=skip,
            limit=limit,
            search=search,
        )

    async def get_customers(
        self,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
    ) -> Sequence[Company]:
        """
        Get list of customer companies.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            search: Search by company name.

        Returns:
            Sequence of customer Company objects.
        """
        return await self.company_repository.get_by_type(
            company_type="customer",
            skip=skip,
            limit=limit,
            search=search,
        )

    async def get_own_company(self) -> Company:
        """
        Get own company.

        Returns:
            Own company object.

        Raises:
            NotFoundError: If own company not found.
        """
        company = await self.company_repository.get_own_company()
        if not company:
            raise NotFoundError("自社情報", "own")
        return company

    async def get_company_count(
        self,
        company_type: Optional[str] = None,
        search: Optional[str] = None,
    ) -> int:
        """
        Get total company count.

        Args:
            company_type: Filter by company type.
            search: Search by company name.

        Returns:
            Total count.
        """
        return await self.company_repository.count(company_type=company_type, search=search)

    async def create_company(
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

        Raises:
            ValidationError: If company type is invalid.
            AlreadyExistsError: If company name already exists.
        """
        self._validate_company_type(company_type)

        # Check if own company already exists
        if company_type == "own":
            existing_own = await self.company_repository.get_own_company()
            if existing_own:
                raise AlreadyExistsError("自社", "会社")

        # Check for duplicate name
        if await self.company_repository.exists_by_name(name):
            raise AlreadyExistsError("会社", "名前")

        return await self.company_repository.create(
            name=name,
            company_type=company_type,
            url=url,
            description=description,
        )

    async def update_company(
        self,
        company_id: UUID,
        name: Optional[str] = None,
        company_type: Optional[str] = None,
        url: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Company:
        """
        Update company attributes.

        Args:
            company_id: Company UUID.
            name: New company name.
            company_type: New company type.
            url: New URL.
            description: New description.

        Returns:
            Updated Company object.

        Raises:
            NotFoundError: If company not found.
            ValidationError: If company type is invalid.
            AlreadyExistsError: If company name already exists.
        """
        company = await self.get_company(company_id)

        if company_type:
            self._validate_company_type(company_type)

        # Check if name already exists (excluding current company)
        if name and name != company.name:
            existing = await self.company_repository.get_by_name(name)
            if existing and existing.id != company_id:
                raise AlreadyExistsError("会社", "名前")

        updated_company = await self.company_repository.update(
            company_id=company_id,
            name=name,
            type=company_type,
            url=url,
            description=description,
        )
        if not updated_company:
            raise NotFoundError("会社", str(company_id))
        return updated_company

    async def delete_company(self, company_id: UUID) -> bool:
        """
        Delete a company.

        Args:
            company_id: Company UUID.

        Returns:
            True if deleted.

        Raises:
            NotFoundError: If company not found.
        """
        await self.get_company(company_id)
        return await self.company_repository.delete(company_id)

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

        Raises:
            NotFoundError: If company not found.
            ValidationError: If coordinates are invalid.
        """
        await self.get_company(company_id)

        # Validate coordinates if provided
        if latitude is not None and (latitude < -90 or latitude > 90):
            raise ValidationError("緯度は-90から90の範囲である必要があります")
        if longitude is not None and (longitude < -180 or longitude > 180):
            raise ValidationError("経度は-180から180の範囲である必要があります")

        return await self.company_repository.add_location(
            company_id=company_id,
            address=address,
            google_map_url=google_map_url,
            latitude=latitude,
            longitude=longitude,
            is_primary=is_primary,
        )

    async def get_locations(self, company_id: UUID) -> Sequence[CompanyLocation]:
        """
        Get all locations for a company.

        Args:
            company_id: Company UUID.

        Returns:
            Sequence of CompanyLocation objects.

        Raises:
            NotFoundError: If company not found.
        """
        await self.get_company(company_id)
        return await self.company_repository.get_locations(company_id)

    async def update_location(
        self,
        location_id: UUID,
        address: Optional[str] = None,
        google_map_url: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        is_primary: Optional[bool] = None,
    ) -> CompanyLocation:
        """
        Update a company location.

        Args:
            location_id: Location UUID.
            address: New address.
            google_map_url: New Google Map URL.
            latitude: New latitude.
            longitude: New longitude.
            is_primary: Whether this is the primary location.

        Returns:
            Updated CompanyLocation object.

        Raises:
            NotFoundError: If location not found.
            ValidationError: If coordinates are invalid.
        """
        # Validate coordinates if provided
        if latitude is not None and (latitude < -90 or latitude > 90):
            raise ValidationError("緯度は-90から90の範囲である必要があります")
        if longitude is not None and (longitude < -180 or longitude > 180):
            raise ValidationError("経度は-180から180の範囲である必要があります")

        location = await self.company_repository.update_location(
            location_id=location_id,
            address=address,
            google_map_url=google_map_url,
            latitude=latitude,
            longitude=longitude,
            is_primary=is_primary,
        )
        if not location:
            raise NotFoundError("所在地", str(location_id))
        return location

    async def delete_location(self, location_id: UUID) -> bool:
        """
        Delete a company location.

        Args:
            location_id: Location UUID.

        Returns:
            True if deleted.

        Raises:
            NotFoundError: If location not found.
        """
        result = await self.company_repository.delete_location(location_id)
        if not result:
            raise NotFoundError("所在地", str(location_id))
        return result

    # Media association operations
    async def add_media(self, company_id: UUID, media_id: UUID) -> bool:
        """
        Associate a media with a company.

        Args:
            company_id: Company UUID.
            media_id: Media UUID.

        Returns:
            True if association created.

        Raises:
            NotFoundError: If company not found.
            AlreadyExistsError: If association already exists.
        """
        await self.get_company(company_id)
        result = await self.company_repository.add_media(company_id, media_id)
        if not result:
            raise AlreadyExistsError("メディア紐づけ", "会社")
        return result

    async def remove_media(self, company_id: UUID, media_id: UUID) -> bool:
        """
        Remove media association from a company.

        Args:
            company_id: Company UUID.
            media_id: Media UUID.

        Returns:
            True if association removed.

        Raises:
            NotFoundError: If company or association not found.
        """
        await self.get_company(company_id)
        result = await self.company_repository.remove_media(company_id, media_id)
        if not result:
            raise NotFoundError("メディア紐づけ", str(media_id))
        return result

    async def get_companies_with_locations(
        self,
        skip: int = 0,
        limit: int = 50,
        company_type: Optional[str] = None,
    ) -> Sequence[Company]:
        """
        Get companies with locations loaded.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records.
            company_type: Filter by company type.

        Returns:
            Sequence of Company objects with locations.
        """
        if company_type:
            self._validate_company_type(company_type)

        return await self.company_repository.get_with_locations(
            skip=skip,
            limit=limit,
            company_type=company_type,
        )
