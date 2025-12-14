"""
Survey Schemas.

アンケート関連のPydanticスキーマ。
"""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# アンケート本体

class SurveyCreate(BaseModel):
    """アンケート作成スキーマ."""

    title: str = Field(..., min_length=1, max_length=200, description="タイトル")
    description: Optional[str] = Field(None, max_length=1000, description="説明")
    start_date: Optional[date] = Field(None, description="開始日")
    end_date: Optional[date] = Field(None, description="終了日")
    is_anonymous: bool = Field(True, description="匿名回答か")


class SurveyUpdate(BaseModel):
    """アンケート更新スキーマ."""

    title: Optional[str] = Field(None, min_length=1, max_length=200, description="タイトル")
    description: Optional[str] = Field(None, max_length=1000, description="説明")
    start_date: Optional[date] = Field(None, description="開始日")
    end_date: Optional[date] = Field(None, description="終了日")
    is_anonymous: Optional[bool] = Field(None, description="匿名回答か")


class SurveyResponse(BaseModel):
    """アンケートレスポンススキーマ."""

    id: str
    title: str
    description: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_anonymous: bool
    status: str
    created_at: str
    response_count: Optional[int] = None

    class Config:
        """Pydantic config."""

        from_attributes = True


class SurveyListResponse(BaseModel):
    """アンケート一覧レスポンス."""

    surveys: list[SurveyResponse]
    total: int


# 質問

class QuestionCreate(BaseModel):
    """質問作成スキーマ."""

    question_text: str = Field(..., min_length=1, max_length=500, description="質問文")
    question_type: str = Field(..., description="質問タイプ（text, single_choice, multiple_choice, rating, date）")
    options: Optional[list[str]] = Field(None, description="選択肢（選択式の場合）")
    is_required: bool = Field(True, description="必須か")
    display_order: Optional[int] = Field(None, description="表示順序")


class QuestionUpdate(BaseModel):
    """質問更新スキーマ."""

    question_text: Optional[str] = Field(None, min_length=1, max_length=500, description="質問文")
    question_type: Optional[str] = Field(None, description="質問タイプ")
    options: Optional[list[str]] = Field(None, description="選択肢")
    is_required: Optional[bool] = Field(None, description="必須か")
    display_order: Optional[int] = Field(None, description="表示順序")


class QuestionResponse(BaseModel):
    """質問レスポンススキーマ."""

    id: str
    question_text: str
    question_type: str
    options: Optional[list[str]] = None
    is_required: bool
    display_order: int

    class Config:
        """Pydantic config."""

        from_attributes = True


# 回答

class AnswerSubmit(BaseModel):
    """個別回答スキーマ."""

    question_id: str = Field(..., description="質問ID")
    answer_text: Optional[str] = Field(None, description="テキスト回答")
    answer_choice: Optional[list[str]] = Field(None, description="選択回答")
    answer_rating: Optional[int] = Field(None, ge=1, le=10, description="評価回答（1-10）")


class SurveySubmit(BaseModel):
    """アンケート回答送信スキーマ."""

    answers: list[AnswerSubmit] = Field(..., description="回答リスト")
    session_id: Optional[str] = Field(None, description="セッションID（匿名時）")


class SubmitResponse(BaseModel):
    """回答送信レスポンス."""

    success: bool
    message: str
    response_count: int


# 集計結果

class QuestionStats(BaseModel):
    """質問統計スキーマ."""

    total_responses: int
    choice_distribution: Optional[dict[str, int]] = None
    average_rating: Optional[float] = None


class QuestionResult(BaseModel):
    """質問結果スキーマ."""

    question_id: str
    question_text: str
    question_type: str
    options: Optional[list[str]] = None
    stats: QuestionStats


class SurveyResults(BaseModel):
    """アンケート結果スキーマ."""

    survey_id: str
    title: str
    response_count: int
    questions: list[QuestionResult]


# エクスポート

class AnswerExport(BaseModel):
    """回答エクスポートスキーマ."""

    text: Optional[str] = None
    choice: Optional[list[str]] = None
    rating: Optional[int] = None


class ResponseExport(BaseModel):
    """回答者エクスポートスキーマ."""

    session_id: str
    user_id: Optional[str] = None
    submitted_at: str
    answers: dict[str, AnswerExport]


class SurveyExport(BaseModel):
    """アンケートエクスポートスキーマ."""

    survey_id: str
    title: str
    questions: list[dict]
    responses: list[ResponseExport]


# 詳細レスポンス（質問含む）

class SurveyDetailResponse(BaseModel):
    """アンケート詳細レスポンス."""

    id: str
    title: str
    description: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_anonymous: bool
    status: str
    created_at: str
    questions: list[QuestionResponse]
    can_respond: bool = True
