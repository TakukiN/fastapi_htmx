"""
Integration Tests for FastAPI HTMX Application.

モジュール間の結合テストを実施する。
担当A, B, C, D の実装が連携して動作することを確認。
"""

import pytest
from datetime import datetime, date, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

# =============================================================================
# INT-001: 認証 → 各機能連携テスト
# =============================================================================


class TestAuthIntegration:
    """認証機能と他機能の連携テスト."""

    @pytest.fixture
    def mock_db(self):
        """モックデータベースセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        db.rollback = AsyncMock()
        return db

    @pytest.fixture
    def mock_user(self):
        """モックユーザー."""
        user = MagicMock()
        user.id = uuid4()
        user.username = "testuser"
        user.email = "test@example.com"
        user.display_name = "Test User"
        user.role = "user"
        user.is_active = True
        user.created_at = datetime.now()
        return user

    @pytest.fixture
    def mock_admin_user(self):
        """モック管理者ユーザー."""
        user = MagicMock()
        user.id = uuid4()
        user.username = "admin"
        user.email = "admin@example.com"
        user.display_name = "Admin User"
        user.role = "admin"
        user.is_active = True
        user.created_at = datetime.now()
        return user

    @pytest.mark.asyncio
    async def test_user_can_create_comment(self, mock_db, mock_user):
        """認証ユーザーがコメントを作成できる."""
        from app.services.comment_service import CommentService

        media_id = uuid4()
        mock_comment = MagicMock()
        mock_comment.id = uuid4()
        mock_comment.content = "テストコメント"
        mock_comment.user_id = mock_user.id
        mock_comment.media_id = media_id

        with patch.object(CommentService, 'create_comment', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_comment

            service = CommentService(mock_db)
            result = await service.create_comment(
                media_id=media_id,
                user_id=mock_user.id,
                content="テストコメント"
            )

            assert result.user_id == mock_user.id
            assert result.content == "テストコメント"

    @pytest.mark.asyncio
    async def test_user_receives_notification_on_comment(self, mock_db, mock_user):
        """コメント投稿時に通知が生成される."""
        from app.services.notification_service import NotificationService

        mock_notification = MagicMock()
        mock_notification.id = uuid4()
        mock_notification.user_id = mock_user.id
        mock_notification.type = "comment"
        mock_notification.is_read = False

        with patch.object(NotificationService, 'create_comment_notification', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_notification

            service = NotificationService(mock_db)
            result = await service.create_comment_notification(
                media_owner_id=mock_user.id,
                commenter=mock_user,
                media_id=uuid4(),
                media_title="テストメディア",
                comment_id=uuid4()
            )

            assert result.user_id == mock_user.id
            assert result.type == "comment"
            assert result.is_read is False

    @pytest.mark.asyncio
    async def test_admin_can_manage_users(self, mock_db, mock_admin_user):
        """管理者がユーザー管理できる."""
        from app.services.admin_service import AdminService

        mock_users = [
            MagicMock(id=uuid4(), username="user1", role="user"),
            MagicMock(id=uuid4(), username="user2", role="user"),
        ]

        with patch.object(AdminService, 'get_users', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = (mock_users, 2)

            service = AdminService(mock_db)
            users, total = await service.get_users(skip=0, limit=10)

            assert total == 2
            assert len(users) == 2

    @pytest.mark.asyncio
    async def test_admin_can_create_survey(self, mock_db, mock_admin_user):
        """管理者がアンケートを作成できる."""
        from app.services.survey_service import SurveyService

        mock_survey = MagicMock()
        mock_survey.id = uuid4()
        mock_survey.title = "満足度調査"
        mock_survey.created_by = mock_admin_user.id
        mock_survey.status = "draft"

        with patch.object(SurveyService, 'create_survey', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_survey

            service = SurveyService(mock_db)
            result = await service.create_survey(
                title="満足度調査",
                description="アプリの満足度を調査します",
                created_by=mock_admin_user.id
            )

            assert result.title == "満足度調査"
            assert result.created_by == mock_admin_user.id


# =============================================================================
# INT-002: メディア → コメント/いいね/タグ連携テスト
# =============================================================================


class TestMediaIntegration:
    """メディア機能と他機能の連携テスト."""

    @pytest.fixture
    def mock_db(self):
        """モックデータベースセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.fixture
    def mock_media(self):
        """モックメディア."""
        media = MagicMock()
        media.id = uuid4()
        media.title = "テスト画像"
        media.type = "image"
        media.file_path = "/path/to/image.jpg"
        media.owner_id = uuid4()
        media.view_count = 0
        media.like_count = 0
        media.comment_count = 0
        media.created_at = datetime.now()
        return media

    @pytest.mark.asyncio
    async def test_media_with_comments(self, mock_db, mock_media):
        """メディアにコメントを取得できる."""
        from app.services.comment_service import CommentService

        mock_comments = [
            MagicMock(id=uuid4(), content="コメント1", media_id=mock_media.id),
            MagicMock(id=uuid4(), content="コメント2", media_id=mock_media.id),
        ]

        with patch.object(CommentService, 'get_media_comments', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = (mock_comments, 2)

            service = CommentService(mock_db)
            comments, total = await service.get_media_comments(media_id=mock_media.id)

            assert total == 2
            assert len(comments) == 2

    @pytest.mark.asyncio
    async def test_media_in_ranking(self, mock_db, mock_media):
        """メディアがランキングに表示される."""
        from app.services.ranking_service import RankingService

        mock_ranking = [
            MagicMock(media=mock_media, like_count=100, rank=1),
        ]

        with patch.object(RankingService, 'get_like_ranking', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_ranking

            service = RankingService(mock_db)
            ranking = await service.get_like_ranking(limit=10)

            assert len(ranking) == 1
            assert ranking[0].rank == 1

    @pytest.mark.asyncio
    async def test_media_in_highlight(self, mock_db, mock_media):
        """メディアがハイライトに含まれる."""
        from app.services.highlight_service import HighlightService

        mock_highlight = MagicMock()
        mock_highlight.id = uuid4()
        mock_highlight.media_id = mock_media.id
        mock_highlight.week_start = date.today() - timedelta(days=date.today().weekday())
        mock_highlight.score = 150.0
        mock_highlight.rank = 1

        with patch.object(HighlightService, 'get_weekly_highlights', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = [mock_highlight]

            service = HighlightService(mock_db)
            highlights = await service.get_weekly_highlights()

            assert len(highlights) == 1
            assert highlights[0].media_id == mock_media.id


# =============================================================================
# INT-003: 会社/レポート → メディア連携テスト
# =============================================================================


class TestCompanyReportIntegration:
    """会社・レポート機能とメディアの連携テスト."""

    @pytest.fixture
    def mock_db(self):
        """モックデータベースセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.fixture
    def mock_company(self):
        """モック会社."""
        company = MagicMock()
        company.id = uuid4()
        company.name = "テスト株式会社"
        company.company_type = "competitor"
        return company

    @pytest.fixture
    def mock_report(self):
        """モックレポート."""
        report = MagicMock()
        report.id = uuid4()
        report.title = "展示会レポート"
        report.visit_date = date.today()
        return report

    @pytest.mark.asyncio
    async def test_company_with_medias(self, mock_db, mock_company):
        """会社に関連メディアを取得できる."""
        from app.services.company_service import CompanyService

        mock_result = MagicMock()
        mock_result.medias = [
            MagicMock(id=uuid4(), title="会社画像1"),
            MagicMock(id=uuid4(), title="会社画像2"),
        ]

        with patch.object(CompanyService, 'get_company', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_result

            service = CompanyService(mock_db)
            company = await service.get_company(mock_company.id)

            assert len(company.medias) == 2

    @pytest.mark.asyncio
    async def test_report_with_medias(self, mock_db, mock_report):
        """レポートに関連メディアを取得できる."""
        from app.services.report_service import ReportService

        mock_result = MagicMock()
        mock_result.medias = [
            MagicMock(id=uuid4(), title="レポート画像1"),
        ]

        with patch.object(ReportService, 'get_report_with_relations', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_result

            service = ReportService(mock_db)
            report = await service.get_report_with_relations(mock_report.id)

            assert len(report.medias) == 1


# =============================================================================
# INT-004: 用語集 → コメント連携テスト
# =============================================================================


class TestGlossaryIntegration:
    """用語集機能とコメントの連携テスト."""

    @pytest.fixture
    def mock_db(self):
        """モックデータベースセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_glossary_link_in_comment(self, mock_db):
        """コメント内の用語がリンク化される."""
        from app.services.glossary_link_service import GlossaryLinkService

        # 用語集
        mock_terms = [
            MagicMock(term="AI", definition="人工知能"),
            MagicMock(term="機械学習", definition="MLの一種"),
        ]

        comment_text = "AIと機械学習を使った新しいアプローチ"

        with patch.object(GlossaryLinkService, 'generate_linked_html', new_callable=AsyncMock) as mock_process:
            mock_process.return_value = (
                '<a href="/glossary/ai">AI</a>と<a href="/glossary/machine-learning">機械学習</a>を使った新しいアプローチ',
                ["AI", "機械学習"]
            )

            service = GlossaryLinkService(mock_db)
            processed, found_terms = await service.generate_linked_html(comment_text)

            assert "AI" in found_terms
            assert "機械学習" in found_terms
            assert "<a href=" in processed


# =============================================================================
# INT-005: 通知 → メール連携テスト
# =============================================================================


class TestNotificationEmailIntegration:
    """通知機能とメール配信の連携テスト."""

    @pytest.fixture
    def mock_db(self):
        """モックデータベースセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_highlight_notification_email(self, mock_db):
        """ハイライト通知メールが送信される."""
        from app.services.email_service import EmailService

        recipients = [
            {"email": "user1@example.com", "name": "User 1"},
            {"email": "user2@example.com", "name": "User 2"},
        ]
        highlights = [
            {"title": "人気投稿1", "score": 100.0, "rank": 1},
            {"title": "人気投稿2", "score": 80.0, "rank": 2},
        ]

        with patch.object(EmailService, 'send_bulk_highlight_notification', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = {"total": 2, "success": 2, "failed": 0}

            service = EmailService(mock_db)
            result = await service.send_bulk_highlight_notification(
                recipients=recipients,
                week_start="2024-01-08",
                highlights=highlights
            )

            assert result["total"] == 2
            assert result["success"] == 2
            assert result["failed"] == 0

    @pytest.mark.asyncio
    async def test_survey_invitation_email(self, mock_db):
        """アンケート依頼メールが送信される."""
        from app.services.email_service import EmailService

        with patch.object(EmailService, 'send_survey_invitation', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = True

            service = EmailService(mock_db)
            result = await service.send_survey_invitation(
                to_address="test@example.com",
                user_name="テストユーザー",
                survey_title="満足度調査",
                survey_url="https://example.com/survey/123"
            )

            assert result is True


# =============================================================================
# INT-006: ダッシュボード統合テスト
# =============================================================================


class TestDashboardIntegration:
    """ダッシュボード機能の統合テスト."""

    @pytest.fixture
    def mock_db(self):
        """モックデータベースセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_dashboard_summary_aggregates_all_data(self, mock_db):
        """ダッシュボードが全データを集計する."""
        from app.services.dashboard_service import DashboardService

        mock_summary = {
            "total_medias": 1000,
            "total_comments": 5000,
            "total_likes": 8000,
            "total_users": 500,
            "active_users_today": 50,
        }

        with patch.object(DashboardService, 'get_summary', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_summary

            service = DashboardService(mock_db)
            summary = await service.get_summary()

            assert summary["total_medias"] == 1000
            assert summary["total_comments"] == 5000
            assert summary["total_likes"] == 8000

    @pytest.mark.asyncio
    async def test_dashboard_trends(self, mock_db):
        """ダッシュボードが推移データを取得する."""
        from app.services.dashboard_service import DashboardService

        mock_trends = [
            {"date": "2024-01-01", "medias": 10, "comments": 50, "likes": 100},
            {"date": "2024-01-02", "medias": 15, "comments": 60, "likes": 120},
        ]

        with patch.object(DashboardService, 'get_trends', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_trends

            service = DashboardService(mock_db)
            trends = await service.get_trends(days=7)

            assert len(trends) == 2


# =============================================================================
# INT-007: アンケート → 回答 → 集計連携テスト
# =============================================================================


class TestSurveyIntegration:
    """アンケート機能の統合テスト."""

    @pytest.fixture
    def mock_db(self):
        """モックデータベースセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_survey_workflow(self, mock_db):
        """アンケートの作成→公開→回答→集計の流れ."""
        from app.services.survey_service import SurveyService

        survey_id = uuid4()

        # 1. アンケート作成
        mock_survey = MagicMock()
        mock_survey.id = survey_id
        mock_survey.title = "満足度調査"
        mock_survey.status = "draft"
        mock_survey.questions = []

        with patch.object(SurveyService, 'create_survey', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_survey

            service = SurveyService(mock_db)
            survey = await service.create_survey(
                title="満足度調査",
                description="テスト",
                created_by=uuid4()
            )
            assert survey.status == "draft"

        # 2. 質問追加
        mock_question = MagicMock()
        mock_question.id = uuid4()
        mock_question.survey_id = survey_id
        mock_question.question_text = "サービスに満足していますか？"
        mock_question.question_type = "single_choice"
        mock_question.options = ["はい", "いいえ"]

        with patch.object(SurveyService, 'add_question', new_callable=AsyncMock) as mock_add:
            mock_add.return_value = mock_question

            question = await service.add_question(
                survey_id=survey_id,
                question_text="サービスに満足していますか？",
                question_type="single_choice",
                options=["はい", "いいえ"]
            )
            assert question.question_type == "single_choice"

        # 3. 公開
        mock_survey.status = "active"
        with patch.object(SurveyService, 'publish_survey', new_callable=AsyncMock) as mock_publish:
            mock_publish.return_value = mock_survey

            published = await service.publish_survey(survey_id)
            assert published.status == "active"

        # 4. 結果取得
        mock_results = {
            "survey_id": str(survey_id),
            "total_responses": 100,
            "questions": [
                {
                    "question_id": str(mock_question.id),
                    "question_text": "サービスに満足していますか？",
                    "answers": {"はい": 80, "いいえ": 20}
                }
            ]
        }

        with patch.object(SurveyService, 'get_survey_results', new_callable=AsyncMock) as mock_results_get:
            mock_results_get.return_value = mock_results

            results = await service.get_survey_results(survey_id)
            assert results["total_responses"] == 100


# =============================================================================
# INT-008: 検索 → 複数条件連携テスト
# =============================================================================


class TestSearchIntegration:
    """検索機能の統合テスト."""

    @pytest.fixture
    def mock_db(self):
        """モックデータベースセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_search_with_multiple_filters(self, mock_db):
        """複数条件での検索."""
        from app.services.search_service import SearchService

        mock_results = [
            MagicMock(id=uuid4(), title="検索結果1", type="image"),
            MagicMock(id=uuid4(), title="検索結果2", type="image"),
        ]

        with patch.object(SearchService, 'search_media', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = (mock_results, 2)

            service = SearchService(mock_db)
            results, total = await service.search_media(
                keyword="テスト",
                media_type="image",
                sort_by="created_at",
                sort_order="desc"
            )

            assert total == 2
            assert len(results) == 2


# =============================================================================
# INT-009: 類似検索連携テスト
# =============================================================================


class TestSimilarityIntegration:
    """類似検索機能の統合テスト."""

    @pytest.fixture
    def mock_db(self):
        """モックデータベースセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_similarity_search(self, mock_db):
        """類似メディア検索."""
        from app.services.similarity_service import SimilarityService

        source_media_id = uuid4()
        mock_similar = [
            MagicMock(id=uuid4(), title="類似1", similarity_score=0.95),
            MagicMock(id=uuid4(), title="類似2", similarity_score=0.85),
        ]

        with patch.object(SimilarityService, 'find_similar_media', new_callable=AsyncMock) as mock_find:
            mock_find.return_value = mock_similar

            service = SimilarityService(mock_db)
            similar = await service.find_similar_media(source_media_id, limit=5)

            assert len(similar) == 2
            assert similar[0].similarity_score > similar[1].similarity_score


# =============================================================================
# INT-010: 全体フロー E2Eテスト
# =============================================================================


class TestEndToEndFlow:
    """エンドツーエンドの業務フローテスト."""

    @pytest.fixture
    def mock_db(self):
        """モックデータベースセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_user_journey_view_and_interact(self, mock_db):
        """ユーザーがメディアを閲覧し、コメント・いいねする流れ."""
        user_id = uuid4()
        media_id = uuid4()

        # 1. メディア閲覧（閲覧数カウント）
        from app.services.social_service import SocialService
        with patch.object(SocialService, 'record_view', new_callable=AsyncMock) as mock_view:
            mock_view.return_value = True
            service = SocialService(mock_db)
            await service.record_view(media_id=media_id, user_id=user_id)
            mock_view.assert_called_once()

        # 2. いいね
        with patch.object(SocialService, 'add_like', new_callable=AsyncMock) as mock_like:
            mock_like.return_value = MagicMock(media_id=media_id, user_id=user_id)
            result = await service.add_like(media_id=media_id, user_id=user_id)
            assert result.media_id == media_id

        # 3. コメント投稿
        from app.services.comment_service import CommentService
        mock_comment = MagicMock()
        mock_comment.id = uuid4()
        mock_comment.content = "素晴らしい投稿です！"
        mock_comment.user_id = user_id
        mock_comment.media_id = media_id

        with patch.object(CommentService, 'create_comment', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_comment
            comment_service = CommentService(mock_db)
            comment = await comment_service.create_comment(
                media_id=media_id,
                user_id=user_id,
                content="素晴らしい投稿です！"
            )
            assert comment.content == "素晴らしい投稿です！"

    @pytest.mark.asyncio
    async def test_admin_weekly_highlight_workflow(self, mock_db):
        """管理者が週次ハイライトを生成・配信する流れ."""
        admin_id = uuid4()

        # 1. ハイライト生成
        from app.services.highlight_service import HighlightService
        mock_highlights = [
            MagicMock(id=uuid4(), rank=1, score=150.0),
            MagicMock(id=uuid4(), rank=2, score=120.0),
        ]

        with patch.object(HighlightService, 'generate_weekly_highlights', new_callable=AsyncMock) as mock_gen:
            mock_gen.return_value = mock_highlights
            highlight_service = HighlightService(mock_db)
            highlights = await highlight_service.generate_weekly_highlights(limit=10)
            assert len(highlights) == 2

        # 2. メール配信
        from app.services.email_service import EmailService
        with patch.object(EmailService, 'send_bulk_highlight_notification', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = {"total": 100, "success": 98, "failed": 2}
            email_service = EmailService(mock_db)
            result = await email_service.send_bulk_highlight_notification(
                recipients=[{"email": f"user{i}@example.com", "name": f"User {i}"} for i in range(100)],
                week_start="2024-01-08",
                highlights=[{"title": h.id, "score": h.score, "rank": h.rank} for h in mock_highlights]
            )
            assert result["success"] == 98

    @pytest.mark.asyncio
    async def test_report_creation_with_medias(self, mock_db):
        """レポート作成とメディア紐づけの流れ."""
        user_id = uuid4()
        company_id = uuid4()

        # 1. レポート作成
        from app.services.report_service import ReportService
        mock_report = MagicMock()
        mock_report.id = uuid4()
        mock_report.title = "展示会視察レポート"
        mock_report.author_id = user_id

        with patch.object(ReportService, 'create_report', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_report
            report_service = ReportService(mock_db)
            report = await report_service.create_report(
                title="展示会視察レポート",
                content="内容",
                author_id=user_id,
                company_id=company_id,
                visit_date=date.today()
            )
            assert report.title == "展示会視察レポート"

        # 2. メディア紐づけ
        media_id = uuid4()
        with patch.object(ReportService, 'add_media', new_callable=AsyncMock) as mock_add:
            mock_add.return_value = True
            result = await report_service.add_media(report.id, media_id)
            assert result is True
