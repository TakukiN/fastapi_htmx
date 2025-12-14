"""
Dashboard Router.

ダッシュボード関連のAPIエンドポイントを定義する。
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.services.dashboard_service import DashboardService

router = APIRouter()


class SummaryResponse(BaseModel):
    """全体サマリーレスポンス."""

    total_medias: int
    total_comments: int
    total_likes: int
    total_favorites: int
    total_users: int
    total_views: int


class PeriodSummaryResponse(BaseModel):
    """期間サマリーレスポンス."""

    period_days: int
    start_date: str
    new_medias: int
    new_comments: int
    new_likes: int
    new_favorites: int
    new_users: int
    new_views: int


class TrendDataPoint(BaseModel):
    """推移データポイント."""

    date: str
    count: int


class TrendsResponse(BaseModel):
    """推移データレスポンス."""

    period_days: int
    interval: str
    medias: list[TrendDataPoint]
    comments: list[TrendDataPoint]
    likes: list[TrendDataPoint]


class KPIItem(BaseModel):
    """KPIアイテム."""

    name: str
    target: int
    actual: int
    achievement_rate: float


class KPIResponse(BaseModel):
    """KPI達成状況レスポンス."""

    kpis: list[KPIItem]
    overall_achievement: float


class UserStatsResponse(BaseModel):
    """ユーザー統計レスポンス."""

    total_users: int
    by_role: dict[str, int]
    active_7days: int
    active_30days: int


class MediaStatsResponse(BaseModel):
    """メディア統計レスポンス."""

    total_medias: int
    by_type: dict[str, int]
    avg_comments_per_media: float


@router.get("/dashboard/summary", response_model=SummaryResponse)
async def get_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SummaryResponse:
    """
    全体サマリー取得API.

    システム全体のサマリーデータを取得する。

    Args:
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        サマリーデータ
    """
    dashboard_service = DashboardService(db)
    summary = await dashboard_service.get_summary()
    return SummaryResponse(**summary)


@router.get("/dashboard/period-summary", response_model=PeriodSummaryResponse)
async def get_period_summary(
    days: int = Query(7, ge=1, le=365, description="集計期間（日数）"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PeriodSummaryResponse:
    """
    期間サマリー取得API.

    指定期間のサマリーデータを取得する。

    Args:
        days: 集計期間
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        期間サマリーデータ
    """
    dashboard_service = DashboardService(db)
    summary = await dashboard_service.get_period_summary(days=days)
    return PeriodSummaryResponse(**summary)


@router.get("/dashboard/trends", response_model=TrendsResponse)
async def get_trends(
    days: int = Query(30, ge=1, le=365, description="集計期間（日数）"),
    interval: str = Query("daily", description="集計間隔（daily/weekly）"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TrendsResponse:
    """
    推移データ取得API.

    投稿数、コメント数、いいね数の推移データを取得する。

    Args:
        days: 集計期間
        interval: 集計間隔
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        推移データ
    """
    dashboard_service = DashboardService(db)
    trends = await dashboard_service.get_trends(days=days, interval=interval)

    return TrendsResponse(
        period_days=trends["period_days"],
        interval=trends["interval"],
        medias=[TrendDataPoint(**d) for d in trends["medias"]],
        comments=[TrendDataPoint(**d) for d in trends["comments"]],
        likes=[TrendDataPoint(**d) for d in trends["likes"]],
    )


@router.get("/dashboard/kpi", response_model=KPIResponse)
async def get_kpi_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> KPIResponse:
    """
    KPI達成状況取得API.

    KPI（月間投稿数、コメント数、いいね数、アクティブユーザー数）の
    達成状況を取得する。

    Args:
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        KPI達成状況
    """
    dashboard_service = DashboardService(db)
    kpi_data = await dashboard_service.get_kpi_status()

    return KPIResponse(
        kpis=[KPIItem(**k) for k in kpi_data["kpis"]],
        overall_achievement=kpi_data["overall_achievement"],
    )


@router.get("/dashboard/users", response_model=UserStatsResponse)
async def get_user_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserStatsResponse:
    """
    ユーザー統計取得API.

    ユーザーに関する統計データを取得する。

    Args:
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        ユーザー統計データ
    """
    dashboard_service = DashboardService(db)
    stats = await dashboard_service.get_user_stats()
    return UserStatsResponse(**stats)


@router.get("/dashboard/medias", response_model=MediaStatsResponse)
async def get_media_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MediaStatsResponse:
    """
    メディア統計取得API.

    メディアに関する統計データを取得する。

    Args:
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        メディア統計データ
    """
    dashboard_service = DashboardService(db)
    stats = await dashboard_service.get_media_stats()
    return MediaStatsResponse(**stats)
