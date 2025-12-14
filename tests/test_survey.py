"""
Survey機能のテスト.

アンケート機能のテストケース。
"""

import pytest
from datetime import date, timedelta
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

from app.services.survey_service import SurveyService
from app.models.survey import SurveyStatus
from app.models.survey_question import QuestionType


class TestSurveyService:
    """アンケートサービスのテスト."""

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
    def survey_service(self, mock_db):
        """アンケートサービスインスタンス."""
        return SurveyService(mock_db)

    @pytest.mark.asyncio
    async def test_create_survey_success(self, survey_service):
        """アンケート作成成功."""
        # リポジトリのモック
        mock_survey = MagicMock()
        mock_survey.id = uuid4()
        mock_survey.title = "テストアンケート"
        survey_service.repository.create_survey = AsyncMock(return_value=mock_survey)

        result = await survey_service.create_survey(
            title="テストアンケート",
            description="テスト用の説明",
            start_date=date.today(),
            end_date=date.today() + timedelta(days=7),
            is_anonymous=True,
        )

        assert result == mock_survey
        survey_service.repository.create_survey.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_survey_title_too_long(self, survey_service):
        """タイトルが長すぎる場合はエラー."""
        with pytest.raises(ValueError) as excinfo:
            await survey_service.create_survey(
                title="あ" * 201,  # 201文字
                is_anonymous=True,
            )
        assert "タイトル" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_create_survey_invalid_dates(self, survey_service):
        """終了日が開始日より前の場合はエラー."""
        with pytest.raises(ValueError) as excinfo:
            await survey_service.create_survey(
                title="テスト",
                start_date=date.today() + timedelta(days=7),
                end_date=date.today(),
                is_anonymous=True,
            )
        assert "終了日" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_add_question_success(self, survey_service):
        """質問追加成功."""
        mock_question = MagicMock()
        mock_question.id = uuid4()
        survey_service.repository.get_questions_by_survey = AsyncMock(return_value=[])
        survey_service.repository.create_question = AsyncMock(return_value=mock_question)

        result = await survey_service.add_question(
            survey_id=uuid4(),
            question_text="好きな色は？",
            question_type="single_choice",
            options=["赤", "青", "緑"],
            is_required=True,
        )

        assert result == mock_question

    @pytest.mark.asyncio
    async def test_add_question_invalid_type(self, survey_service):
        """無効な質問タイプはエラー."""
        with pytest.raises(ValueError) as excinfo:
            await survey_service.add_question(
                survey_id=uuid4(),
                question_text="質問",
                question_type="invalid_type",
            )
        assert "無効な質問タイプ" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_add_question_choice_without_options(self, survey_service):
        """選択式で選択肢がない場合はエラー."""
        with pytest.raises(ValueError) as excinfo:
            await survey_service.add_question(
                survey_id=uuid4(),
                question_text="質問",
                question_type="single_choice",
                options=None,
            )
        assert "選択肢" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_publish_survey_success(self, survey_service):
        """アンケート公開成功."""
        mock_survey = MagicMock()
        mock_survey.questions = [MagicMock()]
        mock_survey.start_date = date.today()
        mock_survey.end_date = date.today() + timedelta(days=7)

        survey_service.repository.get_survey_by_id = AsyncMock(return_value=mock_survey)
        survey_service.repository.update_survey_status = AsyncMock(return_value=mock_survey)

        result = await survey_service.publish_survey(uuid4())

        assert result == mock_survey
        survey_service.repository.update_survey_status.assert_called_once()

    @pytest.mark.asyncio
    async def test_publish_survey_no_questions(self, survey_service):
        """質問がない場合は公開できない."""
        mock_survey = MagicMock()
        mock_survey.questions = []
        mock_survey.start_date = date.today()
        mock_survey.end_date = date.today() + timedelta(days=7)

        survey_service.repository.get_survey_by_id = AsyncMock(return_value=mock_survey)

        with pytest.raises(ValueError) as excinfo:
            await survey_service.publish_survey(uuid4())
        assert "質問" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_submit_responses_success(self, survey_service):
        """回答送信成功."""
        survey_id = uuid4()
        question_id = uuid4()

        mock_survey = MagicMock()
        mock_survey.status = SurveyStatus.ACTIVE
        mock_survey.start_date = date.today() - timedelta(days=1)
        mock_survey.end_date = date.today() + timedelta(days=7)
        mock_survey.is_anonymous = True

        mock_question = MagicMock()
        mock_question.id = question_id
        mock_question.is_required = True
        mock_survey.questions = [mock_question]

        mock_response = MagicMock()

        survey_service.repository.get_survey_by_id = AsyncMock(return_value=mock_survey)
        survey_service.repository.has_user_responded = AsyncMock(return_value=False)
        survey_service.repository.create_response = AsyncMock(return_value=mock_response)

        result = await survey_service.submit_responses(
            survey_id=survey_id,
            answers=[{
                "question_id": str(question_id),
                "answer_text": "テスト回答",
            }],
        )

        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_submit_responses_already_responded(self, survey_service):
        """重複回答はエラー."""
        mock_survey = MagicMock()
        mock_survey.status = SurveyStatus.ACTIVE
        mock_survey.start_date = date.today() - timedelta(days=1)
        mock_survey.end_date = date.today() + timedelta(days=7)
        mock_survey.is_anonymous = True
        mock_survey.questions = []

        survey_service.repository.get_survey_by_id = AsyncMock(return_value=mock_survey)
        survey_service.repository.has_user_responded = AsyncMock(return_value=True)

        with pytest.raises(ValueError) as excinfo:
            await survey_service.submit_responses(
                survey_id=uuid4(),
                answers=[],
                session_id="existing-session",
            )
        assert "回答済み" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_submit_responses_survey_closed(self, survey_service):
        """終了したアンケートには回答できない."""
        mock_survey = MagicMock()
        mock_survey.status = SurveyStatus.CLOSED

        survey_service.repository.get_survey_by_id = AsyncMock(return_value=mock_survey)

        with pytest.raises(ValueError) as excinfo:
            await survey_service.submit_responses(
                survey_id=uuid4(),
                answers=[],
            )
        assert "受け付けていません" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_can_respond_true(self, survey_service):
        """回答可能な場合."""
        mock_survey = MagicMock()
        mock_survey.status = SurveyStatus.ACTIVE
        mock_survey.start_date = date.today() - timedelta(days=1)
        mock_survey.end_date = date.today() + timedelta(days=7)

        survey_service.repository.get_survey_by_id = AsyncMock(return_value=mock_survey)
        survey_service.repository.has_user_responded = AsyncMock(return_value=False)

        result = await survey_service.can_respond(uuid4())

        assert result is True

    @pytest.mark.asyncio
    async def test_can_respond_false_expired(self, survey_service):
        """期限切れの場合は回答不可."""
        mock_survey = MagicMock()
        mock_survey.status = SurveyStatus.ACTIVE
        mock_survey.start_date = date.today() - timedelta(days=14)
        mock_survey.end_date = date.today() - timedelta(days=7)

        survey_service.repository.get_survey_by_id = AsyncMock(return_value=mock_survey)

        result = await survey_service.can_respond(uuid4())

        assert result is False

    @pytest.mark.asyncio
    async def test_get_survey_results(self, survey_service):
        """アンケート結果取得."""
        survey_id = uuid4()
        question_id = uuid4()

        mock_survey = MagicMock()
        mock_survey.title = "テストアンケート"

        mock_question = MagicMock()
        mock_question.id = question_id
        mock_question.question_text = "質問1"
        mock_question.question_type = "single_choice"
        mock_question.options = ["A", "B"]
        mock_survey.questions = [mock_question]

        survey_service.repository.get_survey_by_id = AsyncMock(return_value=mock_survey)
        survey_service.repository.get_response_count = AsyncMock(return_value=10)
        survey_service.repository.get_question_stats = AsyncMock(return_value={
            "total_responses": 10,
            "choice_distribution": {"A": 6, "B": 4},
            "average_rating": None,
        })

        result = await survey_service.get_survey_results(survey_id)

        assert result["title"] == "テストアンケート"
        assert result["response_count"] == 10
        assert len(result["questions"]) == 1


class TestSurveyRouter:
    """アンケートルーターの統合テスト."""

    def test_get_active_surveys_endpoint_exists(self):
        """有効アンケート取得エンドポイントの存在確認."""
        from app.main import app

        # ルート定義を直接確認（DB接続なし）
        routes = [route.path for route in app.routes]
        assert "/api/surveys/active" in routes or any("/surveys/active" in r for r in routes)

    def test_admin_surveys_endpoint_exists(self):
        """管理アンケート一覧エンドポイントの存在確認."""
        from app.main import app

        routes = [route.path for route in app.routes]
        assert "/api/admin/surveys" in routes or any("/admin/surveys" in r for r in routes)
