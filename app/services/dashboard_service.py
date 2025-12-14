"""
Dashboard Service.

ダッシュボード関連のビジネスロジックを提供する。
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comment import Comment
from app.models.media import Media
from app.models.user import User


class DashboardService:
    """
    ダッシュボードサービス.

    KPI/KGIサマリー、推移データなどを提供する。
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize service.

        Args:
            db: AsyncSession instance.
        """
        self.db = db

    async def get_summary(self) -> dict:
        """
        全体サマリーを取得する.

        Returns:
            サマリーデータ
        """
        from app.models.like import Like
        from app.models.favorite import Favorite
        from app.models.view_history import ViewHistory

        # 各種カウント
        media_count = await self._count_table(Media)
        comment_count = await self._count_table(Comment)
        like_count = await self._count_table(Like)
        favorite_count = await self._count_table(Favorite)
        user_count = await self._count_table(User)
        view_count = await self._count_table(ViewHistory)

        return {
            "total_medias": media_count,
            "total_comments": comment_count,
            "total_likes": like_count,
            "total_favorites": favorite_count,
            "total_users": user_count,
            "total_views": view_count,
        }

    async def get_period_summary(
        self,
        days: int = 7,
    ) -> dict:
        """
        期間サマリーを取得する.

        Args:
            days: 集計期間（日数）

        Returns:
            期間サマリーデータ
        """
        from app.models.like import Like
        from app.models.favorite import Favorite
        from app.models.view_history import ViewHistory

        start_date = datetime.utcnow() - timedelta(days=days)

        # 期間内の新規投稿数
        new_media_query = select(func.count(Media.id)).where(
            Media.created_at >= start_date
        )
        new_media_result = await self.db.execute(new_media_query)
        new_medias = new_media_result.scalar() or 0

        # 期間内の新規コメント数
        new_comment_query = select(func.count(Comment.id)).where(
            Comment.created_at >= start_date
        )
        new_comment_result = await self.db.execute(new_comment_query)
        new_comments = new_comment_result.scalar() or 0

        # 期間内の新規いいね数
        new_like_query = select(func.count(Like.id)).where(
            Like.created_at >= start_date
        )
        new_like_result = await self.db.execute(new_like_query)
        new_likes = new_like_result.scalar() or 0

        # 期間内の新規お気に入り数
        new_favorite_query = select(func.count(Favorite.id)).where(
            Favorite.created_at >= start_date
        )
        new_favorite_result = await self.db.execute(new_favorite_query)
        new_favorites = new_favorite_result.scalar() or 0

        # 期間内の新規ユーザー数
        new_user_query = select(func.count(User.id)).where(
            User.created_at >= start_date
        )
        new_user_result = await self.db.execute(new_user_query)
        new_users = new_user_result.scalar() or 0

        # 期間内の閲覧数
        new_view_query = select(func.count(ViewHistory.id)).where(
            ViewHistory.viewed_at >= start_date
        )
        new_view_result = await self.db.execute(new_view_query)
        new_views = new_view_result.scalar() or 0

        return {
            "period_days": days,
            "start_date": start_date.isoformat(),
            "new_medias": new_medias,
            "new_comments": new_comments,
            "new_likes": new_likes,
            "new_favorites": new_favorites,
            "new_users": new_users,
            "new_views": new_views,
        }

    async def get_trends(
        self,
        days: int = 30,
        interval: str = "daily",
    ) -> dict:
        """
        推移データを取得する.

        Args:
            days: 集計期間（日数）
            interval: 集計間隔（daily/weekly）

        Returns:
            推移データ
        """
        from app.models.like import Like

        start_date = datetime.utcnow() - timedelta(days=days)

        # 日別または週別で集計
        if interval == "weekly":
            # 週別集計
            date_trunc = func.date_trunc("week", Media.created_at)
        else:
            # 日別集計
            date_trunc = func.date_trunc("day", Media.created_at)

        # 投稿数推移
        media_trend_query = (
            select(date_trunc.label("date"), func.count(Media.id).label("count"))
            .where(Media.created_at >= start_date)
            .group_by(date_trunc)
            .order_by(date_trunc)
        )
        media_result = await self.db.execute(media_trend_query)
        media_trends = [
            {"date": str(row.date), "count": row.count}
            for row in media_result.all()
        ]

        # コメント数推移
        comment_date_trunc = func.date_trunc(
            "week" if interval == "weekly" else "day",
            Comment.created_at
        )
        comment_trend_query = (
            select(comment_date_trunc.label("date"), func.count(Comment.id).label("count"))
            .where(Comment.created_at >= start_date)
            .group_by(comment_date_trunc)
            .order_by(comment_date_trunc)
        )
        comment_result = await self.db.execute(comment_trend_query)
        comment_trends = [
            {"date": str(row.date), "count": row.count}
            for row in comment_result.all()
        ]

        # いいね数推移
        like_date_trunc = func.date_trunc(
            "week" if interval == "weekly" else "day",
            Like.created_at
        )
        like_trend_query = (
            select(like_date_trunc.label("date"), func.count(Like.id).label("count"))
            .where(Like.created_at >= start_date)
            .group_by(like_date_trunc)
            .order_by(like_date_trunc)
        )
        like_result = await self.db.execute(like_trend_query)
        like_trends = [
            {"date": str(row.date), "count": row.count}
            for row in like_result.all()
        ]

        return {
            "period_days": days,
            "interval": interval,
            "medias": media_trends,
            "comments": comment_trends,
            "likes": like_trends,
        }

    async def get_kpi_status(
        self,
        targets: Optional[dict] = None,
    ) -> dict:
        """
        KPI達成状況を取得する.

        Args:
            targets: KPI目標値（設定されていない場合はデフォルト値を使用）

        Returns:
            KPI達成状況
        """
        # デフォルト目標値
        if targets is None:
            targets = {
                "monthly_medias": 100,
                "monthly_comments": 500,
                "monthly_likes": 1000,
                "active_users": 50,
            }

        # 実績値を取得
        period_summary = await self.get_period_summary(days=30)

        # 月間アクティブユーザー数（30日以内にログインしたユーザー）
        active_users = await self._count_active_users(days=30)

        kpis = []

        # 月間投稿数
        kpis.append({
            "name": "月間投稿数",
            "target": targets.get("monthly_medias", 100),
            "actual": period_summary["new_medias"],
            "achievement_rate": self._calc_rate(
                period_summary["new_medias"],
                targets.get("monthly_medias", 100),
            ),
        })

        # 月間コメント数
        kpis.append({
            "name": "月間コメント数",
            "target": targets.get("monthly_comments", 500),
            "actual": period_summary["new_comments"],
            "achievement_rate": self._calc_rate(
                period_summary["new_comments"],
                targets.get("monthly_comments", 500),
            ),
        })

        # 月間いいね数
        kpis.append({
            "name": "月間いいね数",
            "target": targets.get("monthly_likes", 1000),
            "actual": period_summary["new_likes"],
            "achievement_rate": self._calc_rate(
                period_summary["new_likes"],
                targets.get("monthly_likes", 1000),
            ),
        })

        # アクティブユーザー数
        kpis.append({
            "name": "アクティブユーザー数",
            "target": targets.get("active_users", 50),
            "actual": active_users,
            "achievement_rate": self._calc_rate(
                active_users,
                targets.get("active_users", 50),
            ),
        })

        return {
            "kpis": kpis,
            "overall_achievement": sum(k["achievement_rate"] for k in kpis) / len(kpis),
        }

    async def get_user_stats(self) -> dict:
        """
        ユーザー統計を取得する.

        Returns:
            ユーザー統計データ
        """
        # 総ユーザー数
        total_users = await self._count_table(User)

        # ロール別ユーザー数
        role_query = (
            select(User.role, func.count(User.id).label("count"))
            .group_by(User.role)
        )
        role_result = await self.db.execute(role_query)
        role_stats = {row.role: row.count for row in role_result.all()}

        # アクティブユーザー（7日以内、30日以内）
        active_7days = await self._count_active_users(days=7)
        active_30days = await self._count_active_users(days=30)

        return {
            "total_users": total_users,
            "by_role": role_stats,
            "active_7days": active_7days,
            "active_30days": active_30days,
        }

    async def get_media_stats(self) -> dict:
        """
        メディア統計を取得する.

        Returns:
            メディア統計データ
        """
        # 総メディア数
        total_medias = await self._count_table(Media)

        # タイプ別メディア数
        type_query = (
            select(Media.type, func.count(Media.id).label("count"))
            .group_by(Media.type)
        )
        type_result = await self.db.execute(type_query)
        type_stats = {row.type: row.count for row in type_result.all()}

        # 平均コメント数
        avg_comment_query = select(
            func.avg(
                select(func.count(Comment.id))
                .where(Comment.media_id == Media.id)
                .correlate(Media)
                .scalar_subquery()
            )
        )
        # Note: This is a simplified version
        avg_comments = 0.0  # Placeholder

        return {
            "total_medias": total_medias,
            "by_type": type_stats,
            "avg_comments_per_media": avg_comments,
        }

    async def _count_table(self, model) -> int:
        """テーブルのレコード数をカウントする."""
        query = select(func.count(model.id))
        result = await self.db.execute(query)
        return result.scalar() or 0

    async def _count_active_users(self, days: int) -> int:
        """アクティブユーザー数をカウントする."""
        start_date = datetime.utcnow() - timedelta(days=days)

        # last_login_atがあるユーザーをカウント
        query = select(func.count(User.id)).where(
            User.last_login_at >= start_date
        )
        result = await self.db.execute(query)
        return result.scalar() or 0

    def _calc_rate(self, actual: int, target: int) -> float:
        """達成率を計算する."""
        if target == 0:
            return 0.0
        return min(round(actual / target * 100, 1), 100.0)
