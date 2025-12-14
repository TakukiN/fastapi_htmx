"""
Survey Router.

アンケート関連のAPIエンドポイントを定義する。
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user, get_current_user_optional
from app.middleware.csrf import validate_csrf_token
from app.models.survey import SurveyStatus
from app.models.user import User
from app.schemas.survey import (
    SurveyCreate,
    SurveyUpdate,
    SurveyResponse,
    SurveyListResponse,
    SurveyDetailResponse,
    QuestionCreate,
    QuestionUpdate,
    QuestionResponse,
    SurveySubmit,
    SubmitResponse,
    SurveyResults,
    SurveyExport,
)
from app.services.survey_service import SurveyService

router = APIRouter()


def _convert_survey(survey, response_count: Optional[int] = None) -> SurveyResponse:
    """アンケートをレスポンス形式に変換."""
    return SurveyResponse(
        id=str(survey.id),
        title=survey.title,
        description=survey.description,
        start_date=survey.start_date.isoformat() if survey.start_date else None,
        end_date=survey.end_date.isoformat() if survey.end_date else None,
        is_anonymous=survey.is_anonymous,
        status=survey.status.value if hasattr(survey.status, 'value') else survey.status,
        created_at=survey.created_at.isoformat(),
        response_count=response_count,
    )


def _convert_question(question) -> QuestionResponse:
    """質問をレスポンス形式に変換."""
    return QuestionResponse(
        id=str(question.id),
        question_text=question.question_text,
        question_type=question.question_type,
        options=question.options,
        is_required=question.is_required,
        display_order=question.display_order,
    )


# 公開API

@router.get("/surveys/active", response_model=SurveyListResponse)
async def get_active_surveys(
    db: AsyncSession = Depends(get_db),
) -> SurveyListResponse:
    """
    有効なアンケート一覧取得API.

    現在回答可能なアンケートを取得する。

    Args:
        db: データベースセッション

    Returns:
        アンケート一覧
    """
    survey_service = SurveyService(db)
    surveys = await survey_service.get_active_surveys()

    return SurveyListResponse(
        surveys=[_convert_survey(s) for s in surveys],
        total=len(surveys),
    )


@router.get("/surveys/{survey_id}", response_model=SurveyDetailResponse)
async def get_survey_detail(
    survey_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
) -> SurveyDetailResponse:
    """
    アンケート詳細取得API.

    質問を含むアンケート詳細を取得する。

    Args:
        survey_id: アンケートID
        db: データベースセッション
        current_user: 現在のユーザー（オプション）

    Returns:
        アンケート詳細
    """
    survey_service = SurveyService(db)
    survey = await survey_service.get_survey(survey_id, include_questions=True)

    if not survey:
        raise HTTPException(status_code=404, detail="アンケートが見つかりません")

    # 回答可能か確認
    can_respond = await survey_service.can_respond(
        survey_id,
        user_id=current_user.id if current_user else None,
    )

    return SurveyDetailResponse(
        id=str(survey.id),
        title=survey.title,
        description=survey.description,
        start_date=survey.start_date.isoformat() if survey.start_date else None,
        end_date=survey.end_date.isoformat() if survey.end_date else None,
        is_anonymous=survey.is_anonymous,
        status=survey.status.value if hasattr(survey.status, 'value') else survey.status,
        created_at=survey.created_at.isoformat(),
        questions=[_convert_question(q) for q in sorted(survey.questions, key=lambda x: x.display_order)],
        can_respond=can_respond,
    )


@router.post("/surveys/{survey_id}/submit", response_model=SubmitResponse)
async def submit_survey(
    survey_id: UUID,
    data: SurveySubmit,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
    _: bool = Depends(validate_csrf_token),
) -> SubmitResponse:
    """
    アンケート回答送信API.

    アンケートに回答する。

    Args:
        survey_id: アンケートID
        data: 回答データ
        db: データベースセッション
        current_user: 現在のユーザー（オプション）

    Returns:
        送信結果
    """
    survey_service = SurveyService(db)

    try:
        answers = [
            {
                "question_id": a.question_id,
                "answer_text": a.answer_text,
                "answer_choice": a.answer_choice,
                "answer_rating": a.answer_rating,
            }
            for a in data.answers
        ]

        responses = await survey_service.submit_responses(
            survey_id=survey_id,
            answers=answers,
            user_id=current_user.id if current_user else None,
            session_id=data.session_id,
        )

        return SubmitResponse(
            success=True,
            message="回答を送信しました",
            response_count=len(responses),
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 管理API

@router.get("/admin/surveys", response_model=SurveyListResponse)
async def get_all_surveys(
    status: Optional[str] = Query(None, description="ステータスフィルタ"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SurveyListResponse:
    """
    全アンケート一覧取得API（管理者）.

    全アンケートを取得する。

    Args:
        status: ステータスフィルタ
        limit: 取得件数
        offset: オフセット
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        アンケート一覧
    """
    survey_service = SurveyService(db)

    status_enum = None
    if status:
        try:
            status_enum = SurveyStatus(status)
        except ValueError:
            pass

    surveys = await survey_service.get_all_surveys(
        status=status_enum,
        limit=limit,
        offset=offset,
    )

    return SurveyListResponse(
        surveys=[_convert_survey(s) for s in surveys],
        total=len(surveys),
    )


@router.post("/admin/surveys", response_model=SurveyResponse, status_code=201)
async def create_survey(
    data: SurveyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> SurveyResponse:
    """
    アンケート作成API（管理者）.

    アンケートを作成する。

    Args:
        data: アンケートデータ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        作成されたアンケート
    """
    survey_service = SurveyService(db)

    try:
        survey = await survey_service.create_survey(
            title=data.title,
            description=data.description,
            start_date=data.start_date,
            end_date=data.end_date,
            is_anonymous=data.is_anonymous,
            created_by=current_user.id,
        )

        return _convert_survey(survey)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/admin/surveys/{survey_id}", response_model=SurveyResponse)
async def update_survey(
    survey_id: UUID,
    data: SurveyUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> SurveyResponse:
    """
    アンケート更新API（管理者）.

    アンケートを更新する。

    Args:
        survey_id: アンケートID
        data: 更新データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        更新されたアンケート
    """
    survey_service = SurveyService(db)

    try:
        survey = await survey_service.update_survey(
            survey_id=survey_id,
            title=data.title,
            description=data.description,
            start_date=data.start_date,
            end_date=data.end_date,
            is_anonymous=data.is_anonymous,
        )

        if not survey:
            raise HTTPException(status_code=404, detail="アンケートが見つかりません")

        return _convert_survey(survey)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/admin/surveys/{survey_id}/publish", response_model=SurveyResponse)
async def publish_survey(
    survey_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> SurveyResponse:
    """
    アンケート公開API（管理者）.

    アンケートを公開する。

    Args:
        survey_id: アンケートID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        更新されたアンケート
    """
    survey_service = SurveyService(db)

    try:
        survey = await survey_service.publish_survey(survey_id)

        if not survey:
            raise HTTPException(status_code=404, detail="アンケートが見つかりません")

        return _convert_survey(survey)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/admin/surveys/{survey_id}/close", response_model=SurveyResponse)
async def close_survey(
    survey_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> SurveyResponse:
    """
    アンケート終了API（管理者）.

    アンケートを終了する。

    Args:
        survey_id: アンケートID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        更新されたアンケート
    """
    survey_service = SurveyService(db)
    survey = await survey_service.close_survey(survey_id)

    if not survey:
        raise HTTPException(status_code=404, detail="アンケートが見つかりません")

    return _convert_survey(survey)


@router.delete("/admin/surveys/{survey_id}")
async def delete_survey(
    survey_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
):
    """
    アンケート削除API（管理者）.

    アンケートを削除する。

    Args:
        survey_id: アンケートID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        削除成功メッセージ
    """
    survey_service = SurveyService(db)
    success = await survey_service.delete_survey(survey_id)

    if not success:
        raise HTTPException(status_code=404, detail="アンケートが見つかりません")

    return {"message": "アンケートを削除しました"}


# 質問管理

@router.post("/admin/surveys/{survey_id}/questions", response_model=QuestionResponse, status_code=201)
async def add_question(
    survey_id: UUID,
    data: QuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> QuestionResponse:
    """
    質問追加API（管理者）.

    アンケートに質問を追加する。

    Args:
        survey_id: アンケートID
        data: 質問データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        作成された質問
    """
    survey_service = SurveyService(db)

    try:
        question = await survey_service.add_question(
            survey_id=survey_id,
            question_text=data.question_text,
            question_type=data.question_type,
            options=data.options,
            is_required=data.is_required,
            display_order=data.display_order,
        )

        return _convert_question(question)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/admin/questions/{question_id}", response_model=QuestionResponse)
async def update_question(
    question_id: UUID,
    data: QuestionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> QuestionResponse:
    """
    質問更新API（管理者）.

    質問を更新する。

    Args:
        question_id: 質問ID
        data: 更新データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        更新された質問
    """
    survey_service = SurveyService(db)

    try:
        question = await survey_service.update_question(
            question_id=question_id,
            question_text=data.question_text,
            question_type=data.question_type,
            options=data.options,
            is_required=data.is_required,
            display_order=data.display_order,
        )

        if not question:
            raise HTTPException(status_code=404, detail="質問が見つかりません")

        return _convert_question(question)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/admin/questions/{question_id}")
async def delete_question(
    question_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
):
    """
    質問削除API（管理者）.

    質問を削除する。

    Args:
        question_id: 質問ID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        削除成功メッセージ
    """
    survey_service = SurveyService(db)
    success = await survey_service.delete_question(question_id)

    if not success:
        raise HTTPException(status_code=404, detail="質問が見つかりません")

    return {"message": "質問を削除しました"}


# 集計・エクスポート

@router.get("/admin/surveys/{survey_id}/results", response_model=SurveyResults)
async def get_survey_results(
    survey_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SurveyResults:
    """
    アンケート結果取得API（管理者）.

    アンケートの集計結果を取得する。

    Args:
        survey_id: アンケートID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        集計結果
    """
    survey_service = SurveyService(db)

    try:
        results = await survey_service.get_survey_results(survey_id)
        return SurveyResults(**results)

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/admin/surveys/{survey_id}/export", response_model=SurveyExport)
async def export_survey_responses(
    survey_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SurveyExport:
    """
    アンケート回答エクスポートAPI（管理者）.

    アンケートの回答データをエクスポートする。

    Args:
        survey_id: アンケートID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        エクスポートデータ
    """
    survey_service = SurveyService(db)

    try:
        data = await survey_service.export_responses(survey_id)
        return SurveyExport(**data)

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
