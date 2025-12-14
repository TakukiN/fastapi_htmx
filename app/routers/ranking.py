"""
Ranking Router.

ランキング関連のAPIエンドポイントを定義する。
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.ranking_service import RankingService, RankingPeriod

router = APIRouter()


class MediaRankingItem(BaseModel):
    """ランキングメディアアイテム."""

    rank: int
    media_id: str
    title: str | None
    type: str
    user_id: str | None
    username: str | None
    count: int


class RankingResponse(BaseModel):
    """ランキングレスポンス."""

    period: str
    items: list[MediaRankingItem]


class CompositeRankingItem(BaseModel):
    """総合ランキングアイテム."""

    rank: int
    media_id: str
    title: str | None
    type: str
    user_id: str | None
    username: str | None
    score: float
    likes: int
    comments: int
    views: int


class CompositeRankingResponse(BaseModel):
    """総合ランキングレスポンス."""

    period: str
    items: list[CompositeRankingItem]


def _convert_ranking_items(items, period: str) -> RankingResponse:
    """ランキングアイテムをレスポンス形式に変換."""
    return RankingResponse(
        period=period,
        items=[
            MediaRankingItem(
                rank=item.rank,
                media_id=str(item.media.id),
                title=item.media.title,
                type=item.media.type,
                user_id=str(item.media.user_id) if item.media.user_id else None,
                username=item.media.user.username if item.media.user else None,
                count=item.count,
            )
            for item in items
        ],
    )


@router.get("/rankings/likes", response_model=RankingResponse)
async def get_like_ranking(
    period: str = Query(
        RankingPeriod.WEEKLY,
        description="ランキング期間（daily/weekly/monthly/all_time）",
    ),
    limit: int = Query(10, ge=1, le=100, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> RankingResponse:
    """
    いいねランキング取得API.

    いいね数でのランキングを取得する。

    Args:
        period: ランキング期間
        limit: 取得件数
        db: データベースセッション

    Returns:
        いいねランキング
    """
    ranking_service = RankingService(db)
    items = await ranking_service.get_like_ranking(period=period, limit=limit)
    return _convert_ranking_items(items, period)


@router.get("/rankings/favorites", response_model=RankingResponse)
async def get_favorite_ranking(
    period: str = Query(
        RankingPeriod.WEEKLY,
        description="ランキング期間",
    ),
    limit: int = Query(10, ge=1, le=100, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> RankingResponse:
    """
    お気に入りランキング取得API.

    お気に入り数でのランキングを取得する。

    Args:
        period: ランキング期間
        limit: 取得件数
        db: データベースセッション

    Returns:
        お気に入りランキング
    """
    ranking_service = RankingService(db)
    items = await ranking_service.get_favorite_ranking(period=period, limit=limit)
    return _convert_ranking_items(items, period)


@router.get("/rankings/views", response_model=RankingResponse)
async def get_view_ranking(
    period: str = Query(
        RankingPeriod.WEEKLY,
        description="ランキング期間",
    ),
    limit: int = Query(10, ge=1, le=100, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> RankingResponse:
    """
    閲覧数ランキング取得API.

    閲覧数でのランキングを取得する。

    Args:
        period: ランキング期間
        limit: 取得件数
        db: データベースセッション

    Returns:
        閲覧数ランキング
    """
    ranking_service = RankingService(db)
    items = await ranking_service.get_view_ranking(period=period, limit=limit)
    return _convert_ranking_items(items, period)


@router.get("/rankings/comments", response_model=RankingResponse)
async def get_comment_ranking(
    period: str = Query(
        RankingPeriod.WEEKLY,
        description="ランキング期間",
    ),
    limit: int = Query(10, ge=1, le=100, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> RankingResponse:
    """
    コメント数ランキング取得API.

    コメント数でのランキングを取得する。

    Args:
        period: ランキング期間
        limit: 取得件数
        db: データベースセッション

    Returns:
        コメント数ランキング
    """
    ranking_service = RankingService(db)
    items = await ranking_service.get_comment_ranking(period=period, limit=limit)
    return _convert_ranking_items(items, period)


@router.get("/rankings/composite", response_model=CompositeRankingResponse)
async def get_composite_ranking(
    period: str = Query(
        RankingPeriod.WEEKLY,
        description="ランキング期間",
    ),
    limit: int = Query(10, ge=1, le=100, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> CompositeRankingResponse:
    """
    総合ランキング取得API.

    いいね、コメント、閲覧数を重み付けした総合ランキングを取得する。
    スコア = (いいね × 3) + (コメント × 2) + (閲覧 × 0.1)

    Args:
        period: ランキング期間
        limit: 取得件数
        db: データベースセッション

    Returns:
        総合ランキング
    """
    ranking_service = RankingService(db)
    items = await ranking_service.get_composite_ranking(period=period, limit=limit)

    return CompositeRankingResponse(
        period=period,
        items=[
            CompositeRankingItem(
                rank=item["rank"],
                media_id=str(item["media"].id),
                title=item["media"].title,
                type=item["media"].type,
                user_id=str(item["media"].user_id) if item["media"].user_id else None,
                username=item["media"].user.username if item["media"].user else None,
                score=item["score"],
                likes=item["likes"],
                comments=item["comments"],
                views=item["views"],
            )
            for item in items
        ],
    )
