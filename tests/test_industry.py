"""
Industry and Usage API Tests.

業界・用途管理関連APIのテストケースを定義する（担当C）。
"""

import uuid
from datetime import datetime
from typing import Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.industry import Industry
from app.models.usage import Usage
from app.schemas.industry import (
    IndustryCreate,
    IndustryUpdate,
    IndustryResponse,
    UsageCreate,
    UsageUpdate,
    UsageResponse,
)
from app.services.industry_service import IndustryService


# ============================================================
# Model Tests
# ============================================================


class TestIndustryModel:
    """Tests for Industry model."""

    def test_industry_creation(self) -> None:
        """業界モデルの作成."""
        industry_id = uuid.uuid4()
        industry = Industry(
            id=industry_id,
            name="製造業",
            description="製造業の説明",
        )
        assert industry.id == industry_id
        assert industry.name == "製造業"

    def test_usage_creation(self) -> None:
        """用途モデルの作成."""
        usage_id = uuid.uuid4()
        industry_id = uuid.uuid4()
        usage = Usage(
            id=usage_id,
            name="製品紹介",
            industry_id=industry_id,
            description="製品紹介用途",
        )
        assert usage.id == usage_id
        assert usage.name == "製品紹介"
        assert usage.industry_id == industry_id


# ============================================================
# Schema Tests
# ============================================================


class TestIndustrySchemas:
    """Tests for Industry Schemas."""

    def test_industry_create_valid(self) -> None:
        """有効な業界作成スキーマ."""
        data = IndustryCreate(
            name="製造業",
            description="製造業の説明",
        )
        assert data.name == "製造業"

    def test_industry_create_minimal(self) -> None:
        """最小限の業界作成スキーマ."""
        data = IndustryCreate(
            name="製造業",
        )
        assert data.name == "製造業"
        assert data.description is None

    def test_industry_create_invalid_empty_name(self) -> None:
        """空の名前でエラー."""
        with pytest.raises(ValueError):
            IndustryCreate(name="")

    def test_industry_update_partial(self) -> None:
        """部分更新スキーマ."""
        data = IndustryUpdate(name="更新後名前")
        assert data.name == "更新後名前"
        assert data.description is None


class TestUsageSchemas:
    """Tests for Usage Schemas."""

    def test_usage_create_valid(self) -> None:
        """有効な用途作成スキーマ."""
        data = UsageCreate(
            name="製品紹介",
            description="製品紹介用途",
        )
        assert data.name == "製品紹介"
        assert data.description == "製品紹介用途"

    def test_usage_create_minimal(self) -> None:
        """最小限の用途作成スキーマ."""
        data = UsageCreate(
            name="製品紹介",
        )
        assert data.name == "製品紹介"
        assert data.description is None

    def test_usage_create_invalid_empty_name(self) -> None:
        """空の名前でエラー."""
        with pytest.raises(ValueError):
            UsageCreate(name="")

    def test_usage_update_partial(self) -> None:
        """部分更新スキーマ."""
        data = UsageUpdate(name="更新後名前")
        assert data.name == "更新後名前"
        assert data.description is None


# ============================================================
# Service Tests
# ============================================================


class TestIndustryService:
    """Tests for IndustryService."""

    @pytest.fixture
    def mock_session(self) -> AsyncMock:
        """Create mock database session."""
        session = AsyncMock(spec=AsyncSession)
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.refresh = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self, mock_session: AsyncMock) -> IndustryService:
        """Create service instance."""
        return IndustryService(mock_session)

    @pytest.mark.asyncio
    async def test_get_industry(
        self, service: IndustryService, mock_session: AsyncMock
    ) -> None:
        """業界取得サービステスト."""
        industry_id = uuid.uuid4()
        mock_industry = Industry(
            id=industry_id,
            name="製造業",
            description="製造業の説明",
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_industry
        mock_session.execute.return_value = mock_result

        result = await service.get_industry(industry_id)

        assert result is not None
        assert result.id == industry_id

    @pytest.mark.asyncio
    async def test_get_industry_not_found(
        self, service: IndustryService, mock_session: AsyncMock
    ) -> None:
        """存在しない業界取得でエラー."""
        from app.exceptions import NotFoundError

        industry_id = uuid.uuid4()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        with pytest.raises(NotFoundError):
            await service.get_industry(industry_id)

    @pytest.mark.asyncio
    async def test_get_industry_list(
        self, service: IndustryService, mock_session: AsyncMock
    ) -> None:
        """業界一覧取得サービステスト."""
        mock_industries = [
            Industry(id=uuid.uuid4(), name="製造業"),
            Industry(id=uuid.uuid4(), name="IT"),
        ]

        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = mock_industries
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        result = await service.get_industry_list()

        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_get_usage(
        self, service: IndustryService, mock_session: AsyncMock
    ) -> None:
        """用途取得サービステスト."""
        usage_id = uuid.uuid4()
        mock_usage = Usage(
            id=usage_id,
            name="製品紹介",
            industry_id=uuid.uuid4(),
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_usage
        mock_session.execute.return_value = mock_result

        result = await service.get_usage(usage_id)

        assert result is not None
        assert result.id == usage_id

    @pytest.mark.asyncio
    async def test_get_usage_not_found(
        self, service: IndustryService, mock_session: AsyncMock
    ) -> None:
        """存在しない用途取得でエラー."""
        from app.exceptions import NotFoundError

        usage_id = uuid.uuid4()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        with pytest.raises(NotFoundError):
            await service.get_usage(usage_id)

    @pytest.mark.asyncio
    async def test_get_usages_by_industry(
        self, service: IndustryService, mock_session: AsyncMock
    ) -> None:
        """業界別用途一覧取得サービステスト."""
        industry_id = uuid.uuid4()
        mock_usages = [
            Usage(id=uuid.uuid4(), name="製品紹介", industry_id=industry_id),
            Usage(id=uuid.uuid4(), name="施工事例", industry_id=industry_id),
        ]

        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = mock_usages
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        result = await service.get_usages_by_industry(industry_id)

        assert len(result) == 2
