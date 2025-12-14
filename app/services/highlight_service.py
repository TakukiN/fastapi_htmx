"""
Highlight Service.

週次ハイライト・おすすめ投稿のビジネスロジックを提供する。
"""

from datetime import date, datetime, timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.comment import Comment
from app.models.highlight import Highlight
from app.models.media import Media
from app.models.recommended import Recommended
from app.services.ranking_service import RankingService, RankingPeriod


class HighlightService:
    """
    ハイライトサービス.

    週次ハイライトの生成・取得、おすすめ投稿の管理を行う。
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize service.

        Args:
            db: AsyncSession instance.
        """
        self.db = db
        self.ranking_service = RankingService(db)

    def _get_week_start(self, target_date: Optional[date] = None) -> date:
        """
        週の開始日（月曜日）を取得する.

        Args:
            target_date: 対象日（指定なしで今日）

        Returns:
            週の開始日
        """
        if target_date is None:
            target_date = date.today()
        # 月曜日を週の開始とする
        days_since_monday = target_date.weekday()
        return target_date - timedelta(days=days_since_monday)

    async def generate_weekly_highlights(
        self,
        week_start: Optional[date] = None,
        limit: int = 10,
    ) -> list[Highlight]:
        """
        週次ハイライトを生成する.

        Args:
            week_start: 対象週の開始日（指定なしで今週）
            limit: 取得件数

        Returns:
            生成されたハイライトリスト
        """
        if week_start is None:
            week_start = self._get_week_start()

        # 既存のハイライトを削除（手動選定以外）
        await self.db.execute(
            delete(Highlight).where(
                Highlight.week_start == week_start,
                Highlight.is_manual == False,  # noqa: E712
            )
        )

        # 総合ランキングを取得
        ranking_items = await self.ranking_service.get_composite_ranking(
            period=RankingPeriod.WEEKLY,
            limit=limit,
        )

        highlights = []
        for item in ranking_items:
            highlight = Highlight(
                week_start=week_start,
                media_id=item["media"].id,
                score=item["score"],
                rank=item["rank"],
                is_manual=False,
            )
            self.db.add(highlight)
            highlights.append(highlight)

        await self.db.commit()
        for h in highlights:
            await self.db.refresh(h)

        return highlights

    async def get_weekly_highlights(
        self,
        week_start: Optional[date] = None,
        include_media: bool = True,
    ) -> list[Highlight]:
        """
        週次ハイライトを取得する.

        Args:
            week_start: 対象週の開始日（指定なしで今週）
            include_media: メディア情報を含めるか

        Returns:
            ハイライトリスト
        """
        if week_start is None:
            week_start = self._get_week_start()

        query = (
            select(Highlight)
            .where(Highlight.week_start == week_start)
            .order_by(Highlight.rank)
        )

        if include_media:
            query = query.options(joinedload(Highlight.media))

        result = await self.db.execute(query)
        return list(result.scalars().unique().all())

    async def get_current_highlights(
        self,
        include_media: bool = True,
    ) -> list[Highlight]:
        """
        今週のハイライトを取得する.

        Args:
            include_media: メディア情報を含めるか

        Returns:
            ハイライトリスト
        """
        return await self.get_weekly_highlights(
            week_start=self._get_week_start(),
            include_media=include_media,
        )

    async def add_manual_highlight(
        self,
        media_id: UUID,
        week_start: Optional[date] = None,
        rank: int = 1,
    ) -> Highlight:
        """
        手動でハイライトを追加する.

        Args:
            media_id: メディアID
            week_start: 対象週の開始日
            rank: 順位

        Returns:
            作成されたハイライト
        """
        if week_start is None:
            week_start = self._get_week_start()

        highlight = Highlight(
            week_start=week_start,
            media_id=media_id,
            score=0.0,  # 手動選定はスコア0
            rank=rank,
            is_manual=True,
        )
        self.db.add(highlight)
        await self.db.commit()
        await self.db.refresh(highlight)
        return highlight

    # おすすめ投稿管理

    async def get_recommended_posts(
        self,
        include_media: bool = True,
        active_only: bool = True,
    ) -> list[Recommended]:
        """
        おすすめ投稿を取得する.

        Args:
            include_media: メディア情報を含めるか
            active_only: 有効期間内のみ取得するか

        Returns:
            おすすめ投稿リスト
        """
        query = select(Recommended).order_by(Recommended.display_order)

        if active_only:
            today = date.today()
            query = query.where(
                Recommended.start_date <= today,
                Recommended.end_date >= today,
            )

        if include_media:
            query = query.options(joinedload(Recommended.media))

        result = await self.db.execute(query)
        return list(result.scalars().unique().all())

    async def add_recommended_post(
        self,
        media_id: UUID,
        start_date: date,
        end_date: date,
        display_order: int = 0,
        created_by: Optional[UUID] = None,
    ) -> Recommended:
        """
        おすすめ投稿を追加する.

        Args:
            media_id: メディアID
            start_date: 開始日
            end_date: 終了日
            display_order: 表示順序
            created_by: 作成者ユーザーID

        Returns:
            作成されたおすすめ投稿
        """
        recommended = Recommended(
            media_id=media_id,
            start_date=start_date,
            end_date=end_date,
            display_order=display_order,
            recommended_by=created_by,
        )
        self.db.add(recommended)
        await self.db.commit()
        await self.db.refresh(recommended)
        return recommended

    async def remove_recommended_post(self, recommended_id: UUID) -> None:
        """
        おすすめ投稿を削除する.

        Args:
            recommended_id: おすすめ投稿ID
        """
        await self.db.execute(
            delete(Recommended).where(Recommended.id == recommended_id)
        )
        await self.db.commit()

    # 注目コメント抽出

    async def get_featured_comments(
        self,
        week_start: Optional[date] = None,
        limit: int = 5,
    ) -> list[Comment]:
        """
        注目コメントを抽出する.

        いいね数が多いコメントを取得。

        Args:
            week_start: 対象週の開始日
            limit: 取得件数

        Returns:
            注目コメントリスト
        """
        from app.models.comment_like import CommentLike

        if week_start is None:
            week_start = self._get_week_start()

        week_end = week_start + timedelta(days=7)

        # いいね数でソートしたコメントを取得
        like_count_subquery = (
            select(
                CommentLike.comment_id,
                func.count(CommentLike.id).label("like_count"),
            )
            .where(CommentLike.created_at >= week_start)
            .where(CommentLike.created_at < week_end)
            .group_by(CommentLike.comment_id)
            .subquery()
        )

        query = (
            select(Comment)
            .join(
                like_count_subquery,
                Comment.id == like_count_subquery.c.comment_id,
            )
            .where(Comment.created_at >= week_start)
            .where(Comment.created_at < week_end)
            .options(joinedload(Comment.user), joinedload(Comment.media))
            .order_by(like_count_subquery.c.like_count.desc())
            .limit(limit)
        )

        result = await self.db.execute(query)
        return list(result.scalars().unique().all())

    async def get_highlight_stats(
        self,
        week_start: Optional[date] = None,
    ) -> dict:
        """
        ハイライト統計を取得する.

        Args:
            week_start: 対象週の開始日

        Returns:
            統計データ
        """
        if week_start is None:
            week_start = self._get_week_start()

        week_end = week_start + timedelta(days=7)

        # 週間投稿数
        media_count_query = select(func.count(Media.id)).where(
            Media.created_at >= week_start,
            Media.created_at < week_end,
        )
        media_result = await self.db.execute(media_count_query)
        media_count = media_result.scalar() or 0

        # 週間コメント数
        comment_count_query = select(func.count(Comment.id)).where(
            Comment.created_at >= week_start,
            Comment.created_at < week_end,
        )
        comment_result = await self.db.execute(comment_count_query)
        comment_count = comment_result.scalar() or 0

        # ハイライト数
        highlight_count_query = select(func.count(Highlight.id)).where(
            Highlight.week_start == week_start
        )
        highlight_result = await self.db.execute(highlight_count_query)
        highlight_count = highlight_result.scalar() or 0

        return {
            "week_start": week_start.isoformat(),
            "week_end": week_end.isoformat(),
            "media_count": media_count,
            "comment_count": comment_count,
            "highlight_count": highlight_count,
        }
