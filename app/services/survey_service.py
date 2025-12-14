"""
Survey Service.

アンケート機能のビジネスロジックを提供する。
"""

from datetime import date
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.survey import Survey, SurveyStatus
from app.models.survey_question import SurveyQuestion, QuestionType
from app.models.survey_response import SurveyResponse
from app.repositories.survey_repository import SurveyRepository


class SurveyService:
    """
    アンケートサービス.

    アンケートの作成、回答、集計などのビジネスロジックを提供する。
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize service.

        Args:
            db: AsyncSession instance.
        """
        self.db = db
        self.repository = SurveyRepository(db)

    # アンケート管理

    async def create_survey(
        self,
        title: str,
        description: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        is_anonymous: bool = True,
        created_by: Optional[UUID] = None,
    ) -> Survey:
        """
        アンケートを作成する.

        Args:
            title: タイトル（必須、200文字以内）
            description: 説明（1000文字以内）
            start_date: 開始日
            end_date: 終了日
            is_anonymous: 匿名回答か
            created_by: 作成者ユーザーID

        Returns:
            作成されたアンケート

        Raises:
            ValueError: バリデーションエラー
        """
        # バリデーション
        if not title or len(title) > 200:
            raise ValueError("タイトルは1〜200文字で入力してください")

        if description and len(description) > 1000:
            raise ValueError("説明は1000文字以内で入力してください")

        if start_date and end_date and start_date > end_date:
            raise ValueError("終了日は開始日以降に設定してください")

        return await self.repository.create_survey(
            title=title,
            description=description,
            start_date=start_date,
            end_date=end_date,
            is_anonymous=is_anonymous,
            created_by=created_by,
        )

    async def get_survey(
        self,
        survey_id: UUID,
        include_questions: bool = False,
    ) -> Optional[Survey]:
        """
        アンケートを取得する.

        Args:
            survey_id: アンケートID
            include_questions: 質問を含めるか

        Returns:
            アンケート
        """
        return await self.repository.get_survey_by_id(
            survey_id=survey_id,
            include_questions=include_questions,
        )

    async def get_active_surveys(self) -> list[Survey]:
        """
        有効なアンケート一覧を取得する.

        Returns:
            アンケートリスト
        """
        return await self.repository.get_surveys(active_only=True)

    async def get_all_surveys(
        self,
        status: Optional[SurveyStatus] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Survey]:
        """
        全アンケート一覧を取得する（管理者用）.

        Args:
            status: ステータスフィルタ
            limit: 取得件数
            offset: オフセット

        Returns:
            アンケートリスト
        """
        return await self.repository.get_surveys(
            status=status,
            limit=limit,
            offset=offset,
        )

    async def update_survey(
        self,
        survey_id: UUID,
        title: Optional[str] = None,
        description: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        is_anonymous: Optional[bool] = None,
    ) -> Optional[Survey]:
        """
        アンケートを更新する.

        Args:
            survey_id: アンケートID
            title: タイトル
            description: 説明
            start_date: 開始日
            end_date: 終了日
            is_anonymous: 匿名回答か

        Returns:
            更新されたアンケート
        """
        # バリデーション
        if title is not None and (not title or len(title) > 200):
            raise ValueError("タイトルは1〜200文字で入力してください")

        if description is not None and len(description) > 1000:
            raise ValueError("説明は1000文字以内で入力してください")

        kwargs = {}
        if title is not None:
            kwargs["title"] = title
        if description is not None:
            kwargs["description"] = description
        if start_date is not None:
            kwargs["start_date"] = start_date
        if end_date is not None:
            kwargs["end_date"] = end_date
        if is_anonymous is not None:
            kwargs["is_anonymous"] = is_anonymous

        return await self.repository.update_survey(survey_id, **kwargs)

    async def publish_survey(self, survey_id: UUID) -> Optional[Survey]:
        """
        アンケートを公開する.

        Args:
            survey_id: アンケートID

        Returns:
            更新されたアンケート

        Raises:
            ValueError: 公開できない場合
        """
        survey = await self.repository.get_survey_by_id(
            survey_id, include_questions=True
        )
        if not survey:
            return None

        # 質問が1つ以上あることを確認
        if not survey.questions or len(survey.questions) == 0:
            raise ValueError("質問が1つ以上必要です")

        # 期間が設定されていることを確認
        if not survey.start_date or not survey.end_date:
            raise ValueError("開始日と終了日を設定してください")

        return await self.repository.update_survey_status(
            survey_id, SurveyStatus.ACTIVE
        )

    async def close_survey(self, survey_id: UUID) -> Optional[Survey]:
        """
        アンケートを終了する.

        Args:
            survey_id: アンケートID

        Returns:
            更新されたアンケート
        """
        return await self.repository.update_survey_status(
            survey_id, SurveyStatus.CLOSED
        )

    async def delete_survey(self, survey_id: UUID) -> bool:
        """
        アンケートを削除する.

        Args:
            survey_id: アンケートID

        Returns:
            削除成功したか
        """
        return await self.repository.delete_survey(survey_id)

    # 質問管理

    async def add_question(
        self,
        survey_id: UUID,
        question_text: str,
        question_type: str,
        options: Optional[list[str]] = None,
        is_required: bool = True,
        display_order: Optional[int] = None,
    ) -> SurveyQuestion:
        """
        質問を追加する.

        Args:
            survey_id: アンケートID
            question_text: 質問文（500文字以内）
            question_type: 質問タイプ
            options: 選択肢（選択式の場合必須）
            is_required: 必須か
            display_order: 表示順序

        Returns:
            作成された質問

        Raises:
            ValueError: バリデーションエラー
        """
        # バリデーション
        if not question_text or len(question_text) > 500:
            raise ValueError("質問文は1〜500文字で入力してください")

        valid_types = [t.value for t in QuestionType]
        if question_type not in valid_types:
            raise ValueError(f"無効な質問タイプです: {question_type}")

        # 選択式の場合は選択肢が必須
        if question_type in [QuestionType.SINGLE_CHOICE.value, QuestionType.MULTIPLE_CHOICE.value]:
            if not options or len(options) < 2:
                raise ValueError("選択肢は2つ以上必要です")
            if len(options) > 20:
                raise ValueError("選択肢は20個以内にしてください")

        # 表示順序が指定されていない場合は末尾に追加
        if display_order is None:
            questions = await self.repository.get_questions_by_survey(survey_id)
            display_order = len(questions)

        return await self.repository.create_question(
            survey_id=survey_id,
            question_text=question_text,
            question_type=question_type,
            options=options,
            is_required=is_required,
            display_order=display_order,
        )

    async def get_questions(self, survey_id: UUID) -> list[SurveyQuestion]:
        """
        アンケートの質問一覧を取得する.

        Args:
            survey_id: アンケートID

        Returns:
            質問リスト
        """
        return await self.repository.get_questions_by_survey(survey_id)

    async def update_question(
        self,
        question_id: UUID,
        question_text: Optional[str] = None,
        question_type: Optional[str] = None,
        options: Optional[list[str]] = None,
        is_required: Optional[bool] = None,
        display_order: Optional[int] = None,
    ) -> Optional[SurveyQuestion]:
        """
        質問を更新する.

        Args:
            question_id: 質問ID
            question_text: 質問文
            question_type: 質問タイプ
            options: 選択肢
            is_required: 必須か
            display_order: 表示順序

        Returns:
            更新された質問
        """
        kwargs = {}
        if question_text is not None:
            if not question_text or len(question_text) > 500:
                raise ValueError("質問文は1〜500文字で入力してください")
            kwargs["question_text"] = question_text
        if question_type is not None:
            kwargs["question_type"] = question_type
        if options is not None:
            kwargs["options"] = options
        if is_required is not None:
            kwargs["is_required"] = is_required
        if display_order is not None:
            kwargs["display_order"] = display_order

        return await self.repository.update_question(question_id, **kwargs)

    async def delete_question(self, question_id: UUID) -> bool:
        """
        質問を削除する.

        Args:
            question_id: 質問ID

        Returns:
            削除成功したか
        """
        return await self.repository.delete_question(question_id)

    # 回答

    async def submit_responses(
        self,
        survey_id: UUID,
        answers: list[dict],
        user_id: Optional[UUID] = None,
        session_id: Optional[str] = None,
    ) -> list[SurveyResponse]:
        """
        アンケートに回答する.

        Args:
            survey_id: アンケートID
            answers: 回答リスト（question_id, answer_text/answer_choice/answer_rating）
            user_id: ユーザーID（非匿名時）
            session_id: セッションID（匿名時）

        Returns:
            作成された回答リスト

        Raises:
            ValueError: 回答エラー
        """
        # アンケートの有効性確認
        survey = await self.repository.get_survey_by_id(
            survey_id, include_questions=True
        )
        if not survey:
            raise ValueError("アンケートが見つかりません")

        if survey.status != SurveyStatus.ACTIVE:
            raise ValueError("このアンケートは回答を受け付けていません")

        today = date.today()
        if survey.start_date and today < survey.start_date:
            raise ValueError("このアンケートはまだ開始されていません")
        if survey.end_date and today > survey.end_date:
            raise ValueError("このアンケートは終了しました")

        # 重複回答チェック
        if session_id is None:
            session_id = str(uuid4())

        if await self.repository.has_user_responded(survey_id, user_id, session_id):
            raise ValueError("すでに回答済みです")

        # 必須質問チェック
        required_question_ids = {
            str(q.id) for q in survey.questions if q.is_required
        }
        answered_question_ids = {a["question_id"] for a in answers}

        missing = required_question_ids - answered_question_ids
        if missing:
            raise ValueError("必須の質問に回答してください")

        # 回答を保存
        responses = []
        for answer in answers:
            response = await self.repository.create_response(
                survey_id=survey_id,
                question_id=UUID(answer["question_id"]),
                answer_text=answer.get("answer_text"),
                answer_choice=answer.get("answer_choice"),
                answer_rating=answer.get("answer_rating"),
                user_id=user_id if not survey.is_anonymous else None,
                session_id=session_id,
            )
            responses.append(response)

        return responses

    async def can_respond(
        self,
        survey_id: UUID,
        user_id: Optional[UUID] = None,
        session_id: Optional[str] = None,
    ) -> bool:
        """
        回答可能か確認する.

        Args:
            survey_id: アンケートID
            user_id: ユーザーID
            session_id: セッションID

        Returns:
            回答可能か
        """
        survey = await self.repository.get_survey_by_id(survey_id)
        if not survey:
            return False

        if survey.status != SurveyStatus.ACTIVE:
            return False

        today = date.today()
        if survey.start_date and today < survey.start_date:
            return False
        if survey.end_date and today > survey.end_date:
            return False

        if await self.repository.has_user_responded(survey_id, user_id, session_id):
            return False

        return True

    # 集計

    async def get_survey_results(self, survey_id: UUID) -> dict:
        """
        アンケート結果を取得する.

        Args:
            survey_id: アンケートID

        Returns:
            集計結果
        """
        survey = await self.repository.get_survey_by_id(
            survey_id, include_questions=True
        )
        if not survey:
            raise ValueError("アンケートが見つかりません")

        response_count = await self.repository.get_response_count(survey_id)

        questions_results = []
        for question in survey.questions:
            stats = await self.repository.get_question_stats(question.id)
            questions_results.append({
                "question_id": str(question.id),
                "question_text": question.question_text,
                "question_type": question.question_type,
                "options": question.options,
                "stats": stats,
            })

        return {
            "survey_id": str(survey_id),
            "title": survey.title,
            "response_count": response_count,
            "questions": questions_results,
        }

    async def export_responses(
        self,
        survey_id: UUID,
        format: str = "json",
    ) -> dict | list:
        """
        回答をエクスポートする.

        Args:
            survey_id: アンケートID
            format: 出力形式（json, csv用データ）

        Returns:
            回答データ
        """
        survey = await self.repository.get_survey_by_id(
            survey_id, include_questions=True
        )
        if not survey:
            raise ValueError("アンケートが見つかりません")

        responses = await self.repository.get_responses_by_survey(survey_id)

        # セッションごとにグループ化
        sessions = {}
        for response in responses:
            session_key = response.session_id or str(response.user_id)
            if session_key not in sessions:
                sessions[session_key] = {
                    "session_id": session_key,
                    "user_id": str(response.user_id) if response.user_id else None,
                    "submitted_at": response.created_at.isoformat(),
                    "answers": {},
                }
            sessions[session_key]["answers"][str(response.question_id)] = {
                "text": response.answer_text,
                "choice": response.answer_choice,
                "rating": response.answer_rating,
            }

        return {
            "survey_id": str(survey_id),
            "title": survey.title,
            "questions": [
                {
                    "id": str(q.id),
                    "text": q.question_text,
                    "type": q.question_type,
                }
                for q in survey.questions
            ],
            "responses": list(sessions.values()),
        }
