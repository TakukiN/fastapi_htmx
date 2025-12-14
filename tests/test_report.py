"""
Report API Tests.

レポート管理関連APIのテストケースを定義する（担当C）。
"""

import uuid
from datetime import date, datetime
from typing import Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.report import Report
from app.schemas.report import (
    ReportCreate,
    ReportUpdate,
    ReportResponse,
)
from app.services.report_service import ReportService
from app.repositories.report_repository import ReportRepository


# ============================================================
# Model Tests
# ============================================================


class TestReportModel:
    """Tests for Report model."""

    def test_report_creation(self) -> None:
        """レポートモデルの作成."""
        report_id = uuid.uuid4()
        user_id = uuid.uuid4()
        report = Report(
            id=report_id,
            title="訪問レポート",
            visit_date=date.today(),
            content="詳細内容",
            user_id=user_id,
        )
        assert report.id == report_id
        assert report.title == "訪問レポート"
        assert report.user_id == user_id


# ============================================================
# Schema Tests
# ============================================================


class TestReportSchemas:
    """Tests for Report Schemas."""

    def test_report_create_valid(self) -> None:
        """有効なレポート作成スキーマ."""
        data = ReportCreate(
            title="訪問レポート",
            visit_date=date.today(),
            content="詳細内容",
        )
        assert data.title == "訪問レポート"

    def test_report_create_minimal(self) -> None:
        """最小限のレポート作成スキーマ."""
        data = ReportCreate(
            title="簡易レポート",
            visit_date=date.today(),
        )
        assert data.title == "簡易レポート"
        assert data.content is None

    def test_report_create_invalid_empty_title(self) -> None:
        """空のタイトルでエラー."""
        with pytest.raises(ValueError):
            ReportCreate(
                title="",
                visit_date=date.today(),
            )

    def test_report_update_partial(self) -> None:
        """部分更新スキーマ."""
        data = ReportUpdate(title="更新後タイトル")
        assert data.title == "更新後タイトル"
        assert data.content is None


# ============================================================
# Repository Tests
# ============================================================


class TestReportRepository:
    """Tests for ReportRepository."""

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
    def repository(self, mock_session: AsyncMock) -> ReportRepository:
        """Create repository instance."""
        return ReportRepository(mock_session)

    @pytest.mark.asyncio
    async def test_get_by_id(
        self, repository: ReportRepository, mock_session: AsyncMock
    ) -> None:
        """ID指定でのレポート取得テスト."""
        report_id = uuid.uuid4()
        mock_report = Report(
            id=report_id,
            title="テストレポート",
            visit_date=date.today(),
            user_id=uuid.uuid4(),
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_report
        mock_session.execute.return_value = mock_result

        result = await repository.get_by_id(report_id)

        assert result is not None
        assert result.id == report_id

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(
        self, repository: ReportRepository, mock_session: AsyncMock
    ) -> None:
        """存在しないレポートのID指定テスト."""
        report_id = uuid.uuid4()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await repository.get_by_id(report_id)

        assert result is None


# ============================================================
# Service Tests
# ============================================================


class TestReportService:
    """Tests for ReportService."""

    @pytest.fixture
    def mock_session(self) -> AsyncMock:
        """Create mock database session."""
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def service(self, mock_session: AsyncMock) -> ReportService:
        """Create service instance."""
        return ReportService(mock_session)

    @pytest.mark.asyncio
    async def test_get_report(self, service: ReportService) -> None:
        """レポート取得サービステスト."""
        report_id = uuid.uuid4()
        mock_report = Report(
            id=report_id,
            title="テストレポート",
            visit_date=date.today(),
            user_id=uuid.uuid4(),
        )

        with patch.object(
            service.report_repository, "get_by_id", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = mock_report

            result = await service.get_report(report_id)

            assert result is not None
            assert result.id == report_id

    @pytest.mark.asyncio
    async def test_get_report_not_found(self, service: ReportService) -> None:
        """存在しないレポート取得でエラー."""
        from app.exceptions import NotFoundError

        report_id = uuid.uuid4()

        with patch.object(
            service.report_repository, "get_by_id", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = None

            with pytest.raises(NotFoundError):
                await service.get_report(report_id)

    @pytest.mark.asyncio
    async def test_get_report_with_relations(self, service: ReportService) -> None:
        """関連付きレポート取得サービステスト."""
        report_id = uuid.uuid4()
        mock_report = Report(
            id=report_id,
            title="テストレポート",
            visit_date=date.today(),
            user_id=uuid.uuid4(),
        )

        # Use get_report with all include options
        with patch.object(
            service.report_repository, "get_by_id", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = mock_report

            result = await service.get_report(
                report_id,
                include_visitors=True,
                include_medias=True,
                include_companies=True,
            )

            assert result is not None
            assert result.id == report_id
