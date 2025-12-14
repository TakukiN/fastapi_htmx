"""
Highlight機能のテスト.

週次ハイライト・おすすめ投稿機能のテストケース。
"""

import pytest
from datetime import date, timedelta
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.highlight_service import HighlightService
from app.services.email_service import EmailService


class TestHighlightService:
    """ハイライトサービスのテスト."""

    @pytest.fixture
    def mock_db(self):
        """モックDBセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.add = MagicMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.fixture
    def highlight_service(self, mock_db):
        """ハイライトサービスインスタンス."""
        return HighlightService(mock_db)

    def test_get_week_start_monday(self, highlight_service):
        """週の開始日（月曜日）を正しく取得."""
        # 水曜日の場合
        wednesday = date(2024, 1, 10)  # 2024年1月10日は水曜日
        result = highlight_service._get_week_start(wednesday)
        assert result == date(2024, 1, 8)  # 月曜日

    def test_get_week_start_already_monday(self, highlight_service):
        """月曜日を入力した場合はそのまま返す."""
        monday = date(2024, 1, 8)
        result = highlight_service._get_week_start(monday)
        assert result == monday

    def test_get_week_start_sunday(self, highlight_service):
        """日曜日の場合は前の月曜日を返す."""
        sunday = date(2024, 1, 14)  # 日曜日
        result = highlight_service._get_week_start(sunday)
        assert result == date(2024, 1, 8)  # 前週の月曜日

    @pytest.mark.asyncio
    async def test_generate_weekly_highlights(self, highlight_service, mock_db):
        """週次ハイライト生成."""
        # ランキングサービスのモック
        mock_ranking_items = [
            {
                "media": MagicMock(id=uuid4()),
                "score": 100.0,
                "rank": 1,
            },
            {
                "media": MagicMock(id=uuid4()),
                "score": 80.0,
                "rank": 2,
            },
        ]
        highlight_service.ranking_service.get_composite_ranking = AsyncMock(
            return_value=mock_ranking_items
        )

        result = await highlight_service.generate_weekly_highlights(limit=2)

        assert len(result) == 2
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_weekly_highlights(self, highlight_service, mock_db):
        """週次ハイライト取得."""
        mock_highlights = [MagicMock(), MagicMock()]
        mock_result = MagicMock()
        mock_result.scalars.return_value.unique.return_value.all.return_value = mock_highlights
        mock_db.execute.return_value = mock_result

        result = await highlight_service.get_weekly_highlights()

        assert len(result) == 2
        mock_db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_recommended_posts_active_only(self, highlight_service, mock_db):
        """有効期間内のおすすめ投稿のみ取得."""
        mock_recommendations = [MagicMock()]
        mock_result = MagicMock()
        mock_result.scalars.return_value.unique.return_value.all.return_value = mock_recommendations
        mock_db.execute.return_value = mock_result

        result = await highlight_service.get_recommended_posts(active_only=True)

        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_add_recommended_post(self, highlight_service, mock_db):
        """おすすめ投稿追加."""
        media_id = uuid4()
        user_id = uuid4()
        start_date = date.today()
        end_date = date.today() + timedelta(days=7)

        await highlight_service.add_recommended_post(
            media_id=media_id,
            start_date=start_date,
            end_date=end_date,
            display_order=1,
            created_by=user_id,
        )

        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_remove_recommended_post(self, highlight_service, mock_db):
        """おすすめ投稿削除."""
        recommended_id = uuid4()

        await highlight_service.remove_recommended_post(recommended_id)

        mock_db.execute.assert_called_once()
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_highlight_stats(self, highlight_service, mock_db):
        """ハイライト統計取得."""
        # モック結果設定
        mock_db.execute.return_value.scalar.side_effect = [10, 50, 5]

        result = await highlight_service.get_highlight_stats()

        assert "week_start" in result
        assert "week_end" in result
        assert "media_count" in result
        assert "comment_count" in result
        assert "highlight_count" in result


class TestEmailService:
    """メールサービスのテスト."""

    @pytest.fixture
    def mock_db(self):
        """モックDBセッション."""
        return AsyncMock()

    @pytest.fixture
    def email_service(self, mock_db):
        """メールサービスインスタンス（SMTP未設定）."""
        return EmailService(mock_db)

    @pytest.fixture
    def email_service_with_smtp(self, mock_db):
        """メールサービスインスタンス（SMTP設定済み）."""
        return EmailService(
            mock_db,
            smtp_host="smtp.example.com",
            smtp_port=587,
            smtp_user="user@example.com",
            smtp_password="password",
        )

    @pytest.mark.asyncio
    async def test_send_email_without_smtp(self, email_service):
        """SMTP未設定時はログ出力のみでTrueを返す."""
        result = await email_service.send_email(
            to_address="test@example.com",
            subject="Test Subject",
            body_text="Test body",
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_send_highlight_notification(self, email_service):
        """ハイライト通知メール送信."""
        highlights = [
            {"title": "投稿1", "score": 100.0},
            {"title": "投稿2", "score": 80.0},
        ]

        result = await email_service.send_highlight_notification(
            to_address="test@example.com",
            user_name="テストユーザー",
            week_start="2024-01-08",
            highlights=highlights,
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_send_bulk_highlight_notification(self, email_service):
        """一括ハイライト通知送信."""
        recipients = [
            {"email": "user1@example.com", "name": "ユーザー1"},
            {"email": "user2@example.com", "name": "ユーザー2"},
        ]
        highlights = [{"title": "投稿1", "score": 100.0}]

        result = await email_service.send_bulk_highlight_notification(
            recipients=recipients,
            week_start="2024-01-08",
            highlights=highlights,
        )

        assert result["total"] == 2
        assert result["success"] == 2
        assert result["failed"] == 0

    @pytest.mark.asyncio
    async def test_send_survey_invitation(self, email_service):
        """アンケート依頼メール送信."""
        result = await email_service.send_survey_invitation(
            to_address="test@example.com",
            user_name="テストユーザー",
            survey_title="満足度調査",
            survey_url="https://example.com/survey/123",
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_send_email_with_smtp_error(self, email_service_with_smtp):
        """SMTP送信エラー時はFalseを返す."""
        with patch("smtplib.SMTP") as mock_smtp:
            mock_smtp.side_effect = Exception("Connection failed")

            result = await email_service_with_smtp.send_email(
                to_address="test@example.com",
                subject="Test",
                body_text="Test body",
            )

            assert result is False


class TestHighlightRouter:
    """ハイライトルーターの統合テスト."""

    def test_get_highlights_endpoint_exists(self):
        """ハイライト取得エンドポイントの存在確認."""
        from app.main import app

        # ルート定義を直接確認
        routes = [route.path for route in app.routes]
        assert "/api/highlights" in routes or any("/highlights" in r for r in routes)

    def test_get_current_highlights_endpoint_exists(self):
        """今週のハイライト取得エンドポイントの存在確認."""
        from app.main import app

        routes = [route.path for route in app.routes]
        assert "/api/highlights/current" in routes or any("/highlights/current" in r for r in routes)

    def test_get_recommended_endpoint_exists(self):
        """おすすめ投稿取得エンドポイントの存在確認."""
        from app.main import app

        routes = [route.path for route in app.routes]
        assert "/api/recommended" in routes or any("/recommended" in r for r in routes)

    def test_get_highlight_stats_endpoint_exists(self):
        """ハイライト統計取得エンドポイントの存在確認."""
        from app.main import app

        routes = [route.path for route in app.routes]
        assert "/api/highlights/stats" in routes or any("/highlights/stats" in r for r in routes)
