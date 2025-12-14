"""
Company API Tests.

会社管理関連APIのテストケースを定義する（担当C）。
"""

import uuid
from datetime import datetime
from typing import Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.company import Company
from app.models.company_location import CompanyLocation
from app.schemas.company import (
    CompanyCreate,
    CompanyUpdate,
    CompanyResponse,
    CompanyLocationCreate,
)
from app.services.company_service import CompanyService
from app.repositories.company_repository import CompanyRepository


# ============================================================
# Model Tests
# ============================================================


class TestCompanyModel:
    """Tests for Company model."""

    def test_company_creation(self) -> None:
        """会社モデルの作成."""
        company_id = uuid.uuid4()
        company = Company(
            id=company_id,
            name="テスト株式会社",
            type="competitor",
            description="テスト説明",
            url="https://example.com",
        )
        assert company.id == company_id
        assert company.name == "テスト株式会社"
        assert company.type == "competitor"

    def test_company_location_creation(self) -> None:
        """会社所在地モデルの作成."""
        company_id = uuid.uuid4()
        location_id = uuid.uuid4()
        location = CompanyLocation(
            id=location_id,
            company_id=company_id,
            address="東京都千代田区1-1-1",
            latitude=35.6895,
            longitude=139.6917,
        )
        assert location.company_id == company_id
        assert location.address == "東京都千代田区1-1-1"


# ============================================================
# Schema Tests
# ============================================================


class TestCompanySchemas:
    """Tests for Company Schemas."""

    def test_company_create_valid(self) -> None:
        """有効な会社作成スキーマ."""
        data = CompanyCreate(
            name="テスト株式会社",
            type="competitor",
            description="テスト説明",
            url="https://example.com",
        )
        assert data.name == "テスト株式会社"
        assert data.type == "competitor"

    def test_company_create_minimal(self) -> None:
        """最小限の会社作成スキーマ."""
        data = CompanyCreate(
            name="テスト株式会社",
            type="customer",
        )
        assert data.name == "テスト株式会社"
        assert data.description is None
        assert data.url is None

    def test_company_create_invalid_empty_name(self) -> None:
        """空の名前でエラー."""
        with pytest.raises(ValueError):
            CompanyCreate(name="", type="competitor")

    def test_company_create_invalid_type(self) -> None:
        """無効な会社種別でエラー."""
        with pytest.raises(ValueError):
            CompanyCreate(name="テスト", type="invalid")

    def test_company_update_partial(self) -> None:
        """部分更新スキーマ."""
        data = CompanyUpdate(name="更新後名前")
        assert data.name == "更新後名前"
        assert data.description is None

    def test_company_location_create(self) -> None:
        """会社所在地作成スキーマ."""
        data = CompanyLocationCreate(
            address="東京都千代田区1-1-1",
            latitude=35.6895,
            longitude=139.6917,
        )
        assert data.address == "東京都千代田区1-1-1"
        assert data.latitude == 35.6895


# ============================================================
# Repository Tests
# ============================================================


class TestCompanyRepository:
    """Tests for CompanyRepository."""

    @pytest.fixture
    def mock_session(self) -> AsyncMock:
        """Create mock database session."""
        session = AsyncMock(spec=AsyncSession)
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.refresh = AsyncMock()
        session.delete = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def repository(self, mock_session: AsyncMock) -> CompanyRepository:
        """Create repository instance."""
        return CompanyRepository(mock_session)

    @pytest.mark.asyncio
    async def test_get_by_id(
        self, repository: CompanyRepository, mock_session: AsyncMock
    ) -> None:
        """ID指定での会社取得テスト."""
        company_id = uuid.uuid4()
        mock_company = Company(
            id=company_id,
            name="テスト株式会社",
            type="competitor",
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_company
        mock_session.execute.return_value = mock_result

        result = await repository.get_by_id(company_id)

        assert result is not None
        assert result.id == company_id
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(
        self, repository: CompanyRepository, mock_session: AsyncMock
    ) -> None:
        """存在しない会社のID指定テスト."""
        company_id = uuid.uuid4()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await repository.get_by_id(company_id)

        assert result is None

    @pytest.mark.asyncio
    async def test_get_all(
        self, repository: CompanyRepository, mock_session: AsyncMock
    ) -> None:
        """会社一覧取得テスト."""
        mock_companies = [
            Company(id=uuid.uuid4(), name="競合A", type="competitor"),
            Company(id=uuid.uuid4(), name="競合B", type="competitor"),
        ]

        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = mock_companies
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        result = await repository.get_all()

        assert len(result) == 2


# ============================================================
# Service Tests
# ============================================================


class TestCompanyService:
    """Tests for CompanyService."""

    @pytest.fixture
    def mock_session(self) -> AsyncMock:
        """Create mock database session."""
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def service(self, mock_session: AsyncMock) -> CompanyService:
        """Create service instance."""
        return CompanyService(mock_session)

    def test_valid_company_types(self, service: CompanyService) -> None:
        """有効な会社種別の確認."""
        assert "competitor" in service.VALID_COMPANY_TYPES
        assert "customer" in service.VALID_COMPANY_TYPES
        assert "own" in service.VALID_COMPANY_TYPES

    def test_validate_company_type_valid(self, service: CompanyService) -> None:
        """有効な会社種別の検証."""
        # Should not raise
        service._validate_company_type("competitor")
        service._validate_company_type("customer")
        service._validate_company_type("own")

    def test_validate_company_type_invalid(self, service: CompanyService) -> None:
        """無効な会社種別の検証."""
        from app.exceptions import ValidationError

        with pytest.raises(ValidationError):
            service._validate_company_type("invalid")

    @pytest.mark.asyncio
    async def test_get_company(self, service: CompanyService) -> None:
        """会社取得サービステスト."""
        company_id = uuid.uuid4()
        mock_company = Company(
            id=company_id,
            name="テスト株式会社",
            type="competitor",
        )

        with patch.object(
            service.company_repository, "get_by_id", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = mock_company

            result = await service.get_company(company_id)

            assert result is not None
            assert result.id == company_id

    @pytest.mark.asyncio
    async def test_get_company_not_found(self, service: CompanyService) -> None:
        """存在しない会社取得でエラー."""
        from app.exceptions import NotFoundError

        company_id = uuid.uuid4()

        with patch.object(
            service.company_repository, "get_by_id", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = None

            with pytest.raises(NotFoundError):
                await service.get_company(company_id)

    @pytest.mark.asyncio
    async def test_get_company_list(self, service: CompanyService) -> None:
        """会社一覧取得サービステスト."""
        mock_companies = [
            Company(id=uuid.uuid4(), name="会社A", type="competitor"),
            Company(id=uuid.uuid4(), name="会社B", type="customer"),
        ]

        with patch.object(
            service.company_repository, "get_all", new_callable=AsyncMock
        ) as mock_get_all:
            mock_get_all.return_value = mock_companies

            result = await service.get_company_list()

            assert len(result) == 2

    @pytest.mark.asyncio
    async def test_get_competitors(self, service: CompanyService) -> None:
        """競合会社一覧取得サービステスト."""
        mock_competitors = [
            Company(id=uuid.uuid4(), name="競合A", type="competitor"),
            Company(id=uuid.uuid4(), name="競合B", type="competitor"),
        ]

        with patch.object(
            service.company_repository, "get_by_type", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = mock_competitors

            result = await service.get_competitors()

            assert len(result) == 2
            mock_get.assert_awaited_once_with(
                company_type="competitor",
                skip=0,
                limit=50,
            )

    @pytest.mark.asyncio
    async def test_get_customers(self, service: CompanyService) -> None:
        """顧客会社一覧取得サービステスト."""
        mock_customers = [
            Company(id=uuid.uuid4(), name="顧客A", type="customer"),
        ]

        with patch.object(
            service.company_repository, "get_by_type", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = mock_customers

            result = await service.get_customers()

            assert len(result) == 1
            mock_get.assert_awaited_once_with(
                company_type="customer",
                skip=0,
                limit=50,
            )

    @pytest.mark.asyncio
    async def test_get_own_company(self, service: CompanyService) -> None:
        """自社情報取得サービステスト."""
        mock_own = Company(
            id=uuid.uuid4(),
            name="自社",
            type="own",
        )

        with patch.object(
            service.company_repository, "get_own_company", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = mock_own

            result = await service.get_own_company()

            assert result is not None
            assert result.type == "own"
