"""
Highlight Router.

ハイライト・おすすめ投稿関連のAPIエンドポイントを定義する。
"""

from datetime import date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user
from app.middleware.csrf import validate_csrf_token
from app.models.user import User
from app.services.highlight_service import HighlightService
from app.services.email_service import EmailService

router = APIRouter()


class MediaInfo(BaseModel):
    """メディア情報."""

    id: str
    title: Optional[str] = None
    type: str


class HighlightResponse(BaseModel):
    """ハイライトレスポンス."""

    id: str
    week_start: str
    rank: int
    score: float
    is_manual: bool
    media: Optional[MediaInfo] = None


class HighlightListResponse(BaseModel):
    """ハイライト一覧レスポンス."""

    week_start: str
    highlights: list[HighlightResponse]


class RecommendedResponse(BaseModel):
    """おすすめ投稿レスポンス."""

    id: str
    media_id: str
    start_date: str
    end_date: str
    display_order: int
    media: Optional[MediaInfo] = None


class RecommendedListResponse(BaseModel):
    """おすすめ投稿一覧レスポンス."""

    recommendations: list[RecommendedResponse]


class RecommendedCreate(BaseModel):
    """おすすめ投稿作成スキーマ."""

    media_id: UUID
    start_date: date
    end_date: date
    display_order: int = 0


class HighlightStatsResponse(BaseModel):
    """ハイライト統計レスポンス."""

    week_start: str
    week_end: str
    media_count: int
    comment_count: int
    highlight_count: int


class SendEmailRequest(BaseModel):
    """メール送信リクエスト."""

    week_start: Optional[date] = None


class SendEmailResponse(BaseModel):
    """メール送信レスポンス."""

    total: int
    success: int
    failed: int


def _convert_highlight(h, include_media: bool = False) -> HighlightResponse:
    """ハイライトをレスポンス形式に変換."""
    media = None
    if include_media and h.media:
        media = MediaInfo(
            id=str(h.media.id),
            title=h.media.title,
            type=h.media.type,
        )

    return HighlightResponse(
        id=str(h.id),
        week_start=h.week_start.isoformat(),
        rank=h.rank,
        score=h.score,
        is_manual=h.is_manual,
        media=media,
    )


@router.get("/highlights", response_model=HighlightListResponse)
async def get_highlights(
    week_start: Optional[date] = Query(None, description="対象週の開始日"),
    db: AsyncSession = Depends(get_db),
) -> HighlightListResponse:
    """
    ハイライト一覧取得API.

    指定週のハイライトを取得する。

    Args:
        week_start: 対象週の開始日（指定なしで今週）
        db: データベースセッション

    Returns:
        ハイライト一覧
    """
    highlight_service = HighlightService(db)
    highlights = await highlight_service.get_weekly_highlights(
        week_start=week_start,
        include_media=True,
    )

    actual_week_start = week_start or highlight_service._get_week_start()

    return HighlightListResponse(
        week_start=actual_week_start.isoformat(),
        highlights=[_convert_highlight(h, include_media=True) for h in highlights],
    )


@router.get("/highlights/current", response_model=HighlightListResponse)
async def get_current_highlights(
    db: AsyncSession = Depends(get_db),
) -> HighlightListResponse:
    """
    今週のハイライト取得API.

    今週のハイライトを取得する。

    Args:
        db: データベースセッション

    Returns:
        今週のハイライト
    """
    highlight_service = HighlightService(db)
    highlights = await highlight_service.get_current_highlights(include_media=True)
    week_start = highlight_service._get_week_start()

    return HighlightListResponse(
        week_start=week_start.isoformat(),
        highlights=[_convert_highlight(h, include_media=True) for h in highlights],
    )


@router.post("/highlights/generate", response_model=HighlightListResponse)
async def generate_highlights(
    week_start: Optional[date] = Query(None, description="対象週の開始日"),
    limit: int = Query(10, ge=1, le=20, description="生成件数"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> HighlightListResponse:
    """
    ハイライト生成API（管理者）.

    指定週のハイライトを自動生成する。

    Args:
        week_start: 対象週の開始日
        limit: 生成件数
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        生成されたハイライト
    """
    # 管理者チェック（必要に応じて）
    # if current_user.role != "admin":
    #     raise ForbiddenError("管理者権限が必要です")

    highlight_service = HighlightService(db)
    highlights = await highlight_service.generate_weekly_highlights(
        week_start=week_start,
        limit=limit,
    )

    actual_week_start = week_start or highlight_service._get_week_start()

    return HighlightListResponse(
        week_start=actual_week_start.isoformat(),
        highlights=[_convert_highlight(h, include_media=False) for h in highlights],
    )


@router.get("/highlights/stats", response_model=HighlightStatsResponse)
async def get_highlight_stats(
    week_start: Optional[date] = Query(None, description="対象週の開始日"),
    db: AsyncSession = Depends(get_db),
) -> HighlightStatsResponse:
    """
    ハイライト統計取得API.

    指定週の統計データを取得する。

    Args:
        week_start: 対象週の開始日
        db: データベースセッション

    Returns:
        統計データ
    """
    highlight_service = HighlightService(db)
    stats = await highlight_service.get_highlight_stats(week_start=week_start)
    return HighlightStatsResponse(**stats)


@router.post("/highlights/send-email", response_model=SendEmailResponse)
async def send_highlight_email(
    request: SendEmailRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> SendEmailResponse:
    """
    ハイライトメール配信API.

    ハイライト通知メールを全ユーザーに送信する。

    Args:
        request: リクエストデータ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        送信結果
    """
    from sqlalchemy import select
    from app.models.user import User as UserModel

    highlight_service = HighlightService(db)
    email_service = EmailService(db)

    # ハイライトを取得
    highlights = await highlight_service.get_weekly_highlights(
        week_start=request.week_start,
        include_media=True,
    )

    if not highlights:
        return SendEmailResponse(total=0, success=0, failed=0)

    # ハイライトデータを変換
    highlight_data = [
        {
            "title": h.media.title if h.media else "無題",
            "score": h.score,
            "rank": h.rank,
        }
        for h in highlights
    ]

    # 全ユーザーを取得
    result = await db.execute(select(UserModel).where(UserModel.email.isnot(None)))
    users = result.scalars().all()

    # 受信者リスト作成
    recipients = [
        {
            "email": user.email,
            "name": user.display_name or user.username,
        }
        for user in users
        if user.email
    ]

    week_start = request.week_start or highlight_service._get_week_start()

    # 一括送信
    send_result = await email_service.send_bulk_highlight_notification(
        recipients=recipients,
        week_start=week_start.isoformat(),
        highlights=highlight_data,
    )

    return SendEmailResponse(**send_result)


# おすすめ投稿

@router.get("/recommended", response_model=RecommendedListResponse)
async def get_recommended(
    active_only: bool = Query(True, description="有効期間内のみ取得"),
    db: AsyncSession = Depends(get_db),
) -> RecommendedListResponse:
    """
    おすすめ投稿取得API.

    おすすめ投稿一覧を取得する。

    Args:
        active_only: 有効期間内のみ取得するか
        db: データベースセッション

    Returns:
        おすすめ投稿一覧
    """
    highlight_service = HighlightService(db)
    recommendations = await highlight_service.get_recommended_posts(
        include_media=True,
        active_only=active_only,
    )

    return RecommendedListResponse(
        recommendations=[
            RecommendedResponse(
                id=str(r.id),
                media_id=str(r.media_id),
                start_date=r.start_date.isoformat(),
                end_date=r.end_date.isoformat(),
                display_order=r.display_order,
                media=MediaInfo(
                    id=str(r.media.id),
                    title=r.media.title,
                    type=r.media.type,
                ) if r.media else None,
            )
            for r in recommendations
        ]
    )


@router.post("/recommended", response_model=RecommendedResponse, status_code=201)
async def add_recommended(
    data: RecommendedCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> RecommendedResponse:
    """
    おすすめ投稿設定API（管理者）.

    おすすめ投稿を追加する。

    Args:
        data: おすすめ投稿データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        作成されたおすすめ投稿
    """
    highlight_service = HighlightService(db)
    recommended = await highlight_service.add_recommended_post(
        media_id=data.media_id,
        start_date=data.start_date,
        end_date=data.end_date,
        display_order=data.display_order,
        created_by=current_user.id,
    )

    return RecommendedResponse(
        id=str(recommended.id),
        media_id=str(recommended.media_id),
        start_date=recommended.start_date.isoformat(),
        end_date=recommended.end_date.isoformat(),
        display_order=recommended.display_order,
        media=None,
    )


@router.delete("/recommended/{recommended_id}")
async def remove_recommended(
    recommended_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
):
    """
    おすすめ投稿削除API（管理者）.

    おすすめ投稿を削除する。

    Args:
        recommended_id: おすすめ投稿ID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        削除成功メッセージ
    """
    highlight_service = HighlightService(db)
    await highlight_service.remove_recommended_post(recommended_id)

    return {"message": "おすすめ投稿を削除しました"}
