"""
Ranking Service.

ランキング関連のビジネスロジックを提供する。
"""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.comment import Comment
from app.models.media import Media


class RankingPeriod:
    """ランキング期間."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    ALL_TIME = "all_time"


class RankingItem:
    """ランキングアイテム."""

    def __init__(
        self,
        rank: int,
        media: Media,
        count: int,
    ) -> None:
        """
        Initialize ranking item.

        Args:
            rank: 順位
            media: メディア
            count: カウント（いいね数、閲覧数など）
        """
        self.rank = rank
        self.media = media
        self.count = count


class RankingService:
    """
    ランキングサービス.

    各種ランキングの取得機能を提供する。
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize service.

        Args:
            db: AsyncSession instance.
        """
        self.db = db

    def _get_period_start(self, period: str) -> Optional[datetime]:
        """
        期間の開始日時を取得する.

        Args:
            period: ランキング期間

        Returns:
            開始日時（all_timeの場合はNone）
        """
        now = datetime.utcnow()

        if period == RankingPeriod.DAILY:
            return now - timedelta(days=1)
        elif period == RankingPeriod.WEEKLY:
            return now - timedelta(weeks=1)
        elif period == RankingPeriod.MONTHLY:
            return now - timedelta(days=30)
        else:  # ALL_TIME
            return None

    async def get_like_ranking(
        self,
        period: str = RankingPeriod.WEEKLY,
        limit: int = 10,
    ) -> list[RankingItem]:
        """
        いいねランキングを取得する.

        Args:
            period: ランキング期間
            limit: 取得件数

        Returns:
            ランキングアイテムリスト
        """
        from app.models.like import Like

        period_start = self._get_period_start(period)

        # サブクエリでいいね数を集計
        like_count_subquery = (
            select(
                Like.media_id,
                func.count(Like.id).label("like_count"),
            )
            .group_by(Like.media_id)
        )

        if period_start:
            like_count_subquery = like_count_subquery.where(
                Like.created_at >= period_start
            )

        like_count_subquery = like_count_subquery.subquery()

        # メディアとJOINしてランキング取得
        query = (
            select(Media, like_count_subquery.c.like_count)
            .join(
                like_count_subquery,
                Media.id == like_count_subquery.c.media_id,
            )
            .options(joinedload(Media.user))
            .order_by(desc(like_count_subquery.c.like_count))
            .limit(limit)
        )

        result = await self.db.execute(query)
        rows = result.unique().all()

        return [
            RankingItem(rank=i + 1, media=row[0], count=row[1])
            for i, row in enumerate(rows)
        ]

    async def get_favorite_ranking(
        self,
        period: str = RankingPeriod.WEEKLY,
        limit: int = 10,
    ) -> list[RankingItem]:
        """
        お気に入りランキングを取得する.

        Args:
            period: ランキング期間
            limit: 取得件数

        Returns:
            ランキングアイテムリスト
        """
        from app.models.favorite import Favorite

        period_start = self._get_period_start(period)

        favorite_count_subquery = (
            select(
                Favorite.media_id,
                func.count(Favorite.id).label("favorite_count"),
            )
            .group_by(Favorite.media_id)
        )

        if period_start:
            favorite_count_subquery = favorite_count_subquery.where(
                Favorite.created_at >= period_start
            )

        favorite_count_subquery = favorite_count_subquery.subquery()

        query = (
            select(Media, favorite_count_subquery.c.favorite_count)
            .join(
                favorite_count_subquery,
                Media.id == favorite_count_subquery.c.media_id,
            )
            .options(joinedload(Media.user))
            .order_by(desc(favorite_count_subquery.c.favorite_count))
            .limit(limit)
        )

        result = await self.db.execute(query)
        rows = result.unique().all()

        return [
            RankingItem(rank=i + 1, media=row[0], count=row[1])
            for i, row in enumerate(rows)
        ]

    async def get_view_ranking(
        self,
        period: str = RankingPeriod.WEEKLY,
        limit: int = 10,
    ) -> list[RankingItem]:
        """
        閲覧数ランキングを取得する.

        Args:
            period: ランキング期間
            limit: 取得件数

        Returns:
            ランキングアイテムリスト
        """
        from app.models.view_history import ViewHistory

        period_start = self._get_period_start(period)

        view_count_subquery = (
            select(
                ViewHistory.media_id,
                func.count(ViewHistory.id).label("view_count"),
            )
            .group_by(ViewHistory.media_id)
        )

        if period_start:
            view_count_subquery = view_count_subquery.where(
                ViewHistory.viewed_at >= period_start
            )

        view_count_subquery = view_count_subquery.subquery()

        query = (
            select(Media, view_count_subquery.c.view_count)
            .join(
                view_count_subquery,
                Media.id == view_count_subquery.c.media_id,
            )
            .options(joinedload(Media.user))
            .order_by(desc(view_count_subquery.c.view_count))
            .limit(limit)
        )

        result = await self.db.execute(query)
        rows = result.unique().all()

        return [
            RankingItem(rank=i + 1, media=row[0], count=row[1])
            for i, row in enumerate(rows)
        ]

    async def get_comment_ranking(
        self,
        period: str = RankingPeriod.WEEKLY,
        limit: int = 10,
    ) -> list[RankingItem]:
        """
        コメント数ランキングを取得する.

        Args:
            period: ランキング期間
            limit: 取得件数

        Returns:
            ランキングアイテムリスト
        """
        period_start = self._get_period_start(period)

        comment_count_subquery = (
            select(
                Comment.media_id,
                func.count(Comment.id).label("comment_count"),
            )
            .group_by(Comment.media_id)
        )

        if period_start:
            comment_count_subquery = comment_count_subquery.where(
                Comment.created_at >= period_start
            )

        comment_count_subquery = comment_count_subquery.subquery()

        query = (
            select(Media, comment_count_subquery.c.comment_count)
            .join(
                comment_count_subquery,
                Media.id == comment_count_subquery.c.media_id,
            )
            .options(joinedload(Media.user))
            .order_by(desc(comment_count_subquery.c.comment_count))
            .limit(limit)
        )

        result = await self.db.execute(query)
        rows = result.unique().all()

        return [
            RankingItem(rank=i + 1, media=row[0], count=row[1])
            for i, row in enumerate(rows)
        ]

    async def get_composite_ranking(
        self,
        period: str = RankingPeriod.WEEKLY,
        limit: int = 10,
        like_weight: float = 3.0,
        comment_weight: float = 2.0,
        view_weight: float = 0.1,
    ) -> list[dict]:
        """
        総合ランキングを取得する.

        いいね、コメント、閲覧数を重み付けしてスコア計算。
        スコア = (いいね × like_weight) + (コメント × comment_weight) + (閲覧 × view_weight)

        Args:
            period: ランキング期間
            limit: 取得件数
            like_weight: いいねの重み
            comment_weight: コメントの重み
            view_weight: 閲覧数の重み

        Returns:
            ランキングアイテムリスト（スコア付き）
        """
        # 各ランキングを取得
        like_ranking = await self.get_like_ranking(period, limit * 2)
        comment_ranking = await self.get_comment_ranking(period, limit * 2)
        view_ranking = await self.get_view_ranking(period, limit * 2)

        # メディアIDごとにスコアを集計
        scores: dict[UUID, dict] = {}

        for item in like_ranking:
            media_id = item.media.id
            if media_id not in scores:
                scores[media_id] = {
                    "media": item.media,
                    "likes": 0,
                    "comments": 0,
                    "views": 0,
                }
            scores[media_id]["likes"] = item.count

        for item in comment_ranking:
            media_id = item.media.id
            if media_id not in scores:
                scores[media_id] = {
                    "media": item.media,
                    "likes": 0,
                    "comments": 0,
                    "views": 0,
                }
            scores[media_id]["comments"] = item.count

        for item in view_ranking:
            media_id = item.media.id
            if media_id not in scores:
                scores[media_id] = {
                    "media": item.media,
                    "likes": 0,
                    "comments": 0,
                    "views": 0,
                }
            scores[media_id]["views"] = item.count

        # スコア計算
        for media_id, data in scores.items():
            data["score"] = (
                data["likes"] * like_weight
                + data["comments"] * comment_weight
                + data["views"] * view_weight
            )

        # スコア順でソート
        sorted_items = sorted(
            scores.values(),
            key=lambda x: x["score"],
            reverse=True,
        )[:limit]

        # ランク付け
        result = []
        for i, item in enumerate(sorted_items):
            result.append({
                "rank": i + 1,
                "media": item["media"],
                "score": item["score"],
                "likes": item["likes"],
                "comments": item["comments"],
                "views": item["views"],
            })

        return result
