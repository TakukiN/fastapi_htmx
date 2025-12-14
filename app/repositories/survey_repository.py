"""
Survey Repository.

アンケート関連のデータアクセスを提供する。
"""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.survey import Survey, SurveyStatus
from app.models.survey_question import SurveyQuestion
from app.models.survey_response import SurveyResponse


class SurveyRepository:
    """
    アンケートリポジトリ.

    アンケート関連のCRUD操作を提供する。
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize repository.

        Args:
            db: AsyncSession instance.
        """
        self.db = db

    # アンケート本体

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
            title: タイトル
            description: 説明
            start_date: 開始日
            end_date: 終了日
            is_anonymous: 匿名回答か
            created_by: 作成者ユーザーID

        Returns:
            作成されたアンケート
        """
        survey = Survey(
            title=title,
            description=description,
            start_date=start_date,
            end_date=end_date,
            is_anonymous=is_anonymous,
            status=SurveyStatus.DRAFT,
            created_by=created_by,
        )
        self.db.add(survey)
        await self.db.commit()
        await self.db.refresh(survey)
        return survey

    async def get_survey_by_id(
        self,
        survey_id: UUID,
        include_questions: bool = False,
    ) -> Optional[Survey]:
        """
        IDでアンケートを取得する.

        Args:
            survey_id: アンケートID
            include_questions: 質問を含めるか

        Returns:
            アンケート（存在しない場合None）
        """
        query = select(Survey).where(Survey.id == survey_id)

        if include_questions:
            query = query.options(joinedload(Survey.questions))

        result = await self.db.execute(query)
        return result.scalars().unique().first()

    async def get_surveys(
        self,
        status: Optional[SurveyStatus] = None,
        active_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Survey]:
        """
        アンケート一覧を取得する.

        Args:
            status: ステータスフィルタ
            active_only: 有効期間内のみ
            limit: 取得件数
            offset: オフセット

        Returns:
            アンケートリスト
        """
        query = select(Survey).order_by(Survey.created_at.desc())

        if status:
            query = query.where(Survey.status == status)

        if active_only:
            today = date.today()
            query = query.where(
                Survey.status == SurveyStatus.ACTIVE,
                Survey.start_date <= today,
                Survey.end_date >= today,
            )

        query = query.limit(limit).offset(offset)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update_survey(
        self,
        survey_id: UUID,
        **kwargs,
    ) -> Optional[Survey]:
        """
        アンケートを更新する.

        Args:
            survey_id: アンケートID
            **kwargs: 更新フィールド

        Returns:
            更新されたアンケート
        """
        survey = await self.get_survey_by_id(survey_id)
        if not survey:
            return None

        for key, value in kwargs.items():
            if hasattr(survey, key):
                setattr(survey, key, value)

        await self.db.commit()
        await self.db.refresh(survey)
        return survey

    async def update_survey_status(
        self,
        survey_id: UUID,
        status: SurveyStatus,
    ) -> Optional[Survey]:
        """
        アンケートのステータスを更新する.

        Args:
            survey_id: アンケートID
            status: 新しいステータス

        Returns:
            更新されたアンケート
        """
        return await self.update_survey(survey_id, status=status)

    async def delete_survey(self, survey_id: UUID) -> bool:
        """
        アンケートを削除する.

        Args:
            survey_id: アンケートID

        Returns:
            削除成功したか
        """
        survey = await self.get_survey_by_id(survey_id)
        if not survey:
            return False

        await self.db.delete(survey)
        await self.db.commit()
        return True

    # 質問

    async def create_question(
        self,
        survey_id: UUID,
        question_text: str,
        question_type: str,
        options: Optional[list[str]] = None,
        is_required: bool = True,
        display_order: int = 0,
    ) -> SurveyQuestion:
        """
        質問を作成する.

        Args:
            survey_id: アンケートID
            question_text: 質問文
            question_type: 質問タイプ
            options: 選択肢（選択式の場合）
            is_required: 必須か
            display_order: 表示順序

        Returns:
            作成された質問
        """
        question = SurveyQuestion(
            survey_id=survey_id,
            question_text=question_text,
            question_type=question_type,
            options=options,
            is_required=is_required,
            display_order=display_order,
        )
        self.db.add(question)
        await self.db.commit()
        await self.db.refresh(question)
        return question

    async def get_questions_by_survey(
        self,
        survey_id: UUID,
    ) -> list[SurveyQuestion]:
        """
        アンケートの質問一覧を取得する.

        Args:
            survey_id: アンケートID

        Returns:
            質問リスト
        """
        query = (
            select(SurveyQuestion)
            .where(SurveyQuestion.survey_id == survey_id)
            .order_by(SurveyQuestion.display_order)
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update_question(
        self,
        question_id: UUID,
        **kwargs,
    ) -> Optional[SurveyQuestion]:
        """
        質問を更新する.

        Args:
            question_id: 質問ID
            **kwargs: 更新フィールド

        Returns:
            更新された質問
        """
        query = select(SurveyQuestion).where(SurveyQuestion.id == question_id)
        result = await self.db.execute(query)
        question = result.scalars().first()

        if not question:
            return None

        for key, value in kwargs.items():
            if hasattr(question, key):
                setattr(question, key, value)

        await self.db.commit()
        await self.db.refresh(question)
        return question

    async def delete_question(self, question_id: UUID) -> bool:
        """
        質問を削除する.

        Args:
            question_id: 質問ID

        Returns:
            削除成功したか
        """
        query = select(SurveyQuestion).where(SurveyQuestion.id == question_id)
        result = await self.db.execute(query)
        question = result.scalars().first()

        if not question:
            return False

        await self.db.delete(question)
        await self.db.commit()
        return True

    # 回答

    async def create_response(
        self,
        survey_id: UUID,
        question_id: UUID,
        answer_text: Optional[str] = None,
        answer_choice: Optional[list[str]] = None,
        answer_rating: Optional[int] = None,
        user_id: Optional[UUID] = None,
        session_id: Optional[str] = None,
    ) -> SurveyResponse:
        """
        回答を作成する.

        Args:
            survey_id: アンケートID
            question_id: 質問ID
            answer_text: テキスト回答
            answer_choice: 選択回答
            answer_rating: 評価回答
            user_id: ユーザーID（非匿名時）
            session_id: セッションID（匿名時）

        Returns:
            作成された回答
        """
        response = SurveyResponse(
            survey_id=survey_id,
            question_id=question_id,
            answer_text=answer_text,
            answer_choice=answer_choice,
            answer_rating=answer_rating,
            user_id=user_id,
            session_id=session_id,
        )
        self.db.add(response)
        await self.db.commit()
        await self.db.refresh(response)
        return response

    async def get_responses_by_survey(
        self,
        survey_id: UUID,
        question_id: Optional[UUID] = None,
    ) -> list[SurveyResponse]:
        """
        アンケートの回答一覧を取得する.

        Args:
            survey_id: アンケートID
            question_id: 質問ID（特定質問のみ）

        Returns:
            回答リスト
        """
        query = (
            select(SurveyResponse)
            .where(SurveyResponse.survey_id == survey_id)
            .order_by(SurveyResponse.created_at)
        )

        if question_id:
            query = query.where(SurveyResponse.question_id == question_id)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_user_responses(
        self,
        survey_id: UUID,
        user_id: Optional[UUID] = None,
        session_id: Optional[str] = None,
    ) -> list[SurveyResponse]:
        """
        ユーザーの回答を取得する.

        Args:
            survey_id: アンケートID
            user_id: ユーザーID
            session_id: セッションID

        Returns:
            回答リスト
        """
        query = select(SurveyResponse).where(SurveyResponse.survey_id == survey_id)

        if user_id:
            query = query.where(SurveyResponse.user_id == user_id)
        elif session_id:
            query = query.where(SurveyResponse.session_id == session_id)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def has_user_responded(
        self,
        survey_id: UUID,
        user_id: Optional[UUID] = None,
        session_id: Optional[str] = None,
    ) -> bool:
        """
        ユーザーが回答済みか確認する.

        Args:
            survey_id: アンケートID
            user_id: ユーザーID
            session_id: セッションID

        Returns:
            回答済みか
        """
        responses = await self.get_user_responses(survey_id, user_id, session_id)
        return len(responses) > 0

    async def get_response_count(self, survey_id: UUID) -> int:
        """
        アンケートの回答者数を取得する.

        Args:
            survey_id: アンケートID

        Returns:
            回答者数
        """
        # ユニークな回答者（user_id または session_id）をカウント
        query = select(func.count(func.distinct(SurveyResponse.session_id))).where(
            SurveyResponse.survey_id == survey_id
        )
        result = await self.db.execute(query)
        return result.scalar() or 0

    async def get_question_stats(
        self,
        question_id: UUID,
    ) -> dict:
        """
        質問の回答統計を取得する.

        Args:
            question_id: 質問ID

        Returns:
            統計データ
        """
        query = select(SurveyResponse).where(SurveyResponse.question_id == question_id)
        result = await self.db.execute(query)
        responses = list(result.scalars().all())

        total = len(responses)

        # 選択回答の集計
        choice_counts = {}
        rating_sum = 0
        rating_count = 0

        for response in responses:
            if response.answer_choice:
                for choice in response.answer_choice:
                    choice_counts[choice] = choice_counts.get(choice, 0) + 1
            if response.answer_rating is not None:
                rating_sum += response.answer_rating
                rating_count += 1

        return {
            "total_responses": total,
            "choice_distribution": choice_counts,
            "average_rating": rating_sum / rating_count if rating_count > 0 else None,
        }
