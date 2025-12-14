"""
Comment Repository.

コメントデータへのアクセスを抽象化するリポジトリクラス。
"""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.comment import Comment
from app.models.comment_like import CommentLike


class CommentRepository:
    """
    Repository for Comment data access.

    Provides methods for CRUD operations on Comment model.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize CommentRepository.

        Args:
            db: Async database session.
        """
        self.db = db

    async def get_by_id(
        self,
        comment_id: UUID,
        include_user: bool = False,
        include_likes: bool = False,
    ) -> Optional[Comment]:
        """
        Get comment by ID.

        Args:
            comment_id: Comment UUID.
            include_user: Include user relationship.
            include_likes: Include likes relationship.

        Returns:
            Comment if found, None otherwise.
        """
        query = select(Comment).where(Comment.id == comment_id)

        if include_user:
            query = query.options(joinedload(Comment.user))
        if include_likes:
            query = query.options(joinedload(Comment.likes))

        result = await self.db.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_by_media_id(
        self,
        media_id: UUID,
        skip: int = 0,
        limit: int = 100,
        include_user: bool = True,
        include_likes: bool = False,
    ) -> Sequence[Comment]:
        """
        Get comments for a specific media.

        Args:
            media_id: Media UUID.
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            include_user: Include user relationship.
            include_likes: Include likes relationship.

        Returns:
            Sequence of Comment objects.
        """
        query = select(Comment).where(Comment.media_id == media_id)

        if include_user:
            query = query.options(joinedload(Comment.user))
        if include_likes:
            query = query.options(joinedload(Comment.likes))

        query = query.order_by(Comment.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.unique().scalars().all()

    async def get_by_user_id(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Comment]:
        """
        Get comments by user.

        Args:
            user_id: User UUID.
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            Sequence of Comment objects.
        """
        query = (
            select(Comment)
            .where(Comment.user_id == user_id)
            .order_by(Comment.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(query)
        return result.scalars().all()

    async def count_by_media_id(self, media_id: UUID) -> int:
        """
        Count comments for a specific media.

        Args:
            media_id: Media UUID.

        Returns:
            Comment count.
        """
        result = await self.db.execute(
            select(func.count(Comment.id)).where(Comment.media_id == media_id)
        )
        return result.scalar_one()

    async def count_by_user_id(self, user_id: UUID) -> int:
        """
        Count comments by user.

        Args:
            user_id: User UUID.

        Returns:
            Comment count.
        """
        result = await self.db.execute(
            select(func.count(Comment.id)).where(Comment.user_id == user_id)
        )
        return result.scalar_one()

    async def create(
        self,
        media_id: UUID,
        user_id: UUID,
        content: str,
        position_x: Optional[float] = None,
        position_y: Optional[float] = None,
        video_time: Optional[int] = None,
    ) -> Comment:
        """
        Create a new comment.

        Args:
            media_id: Media UUID.
            user_id: User UUID.
            content: Comment content.
            position_x: X coordinate on image (0-100%).
            position_y: Y coordinate on image (0-100%).
            video_time: Video playback time in seconds.

        Returns:
            Created Comment object.
        """
        comment = Comment(
            media_id=media_id,
            user_id=user_id,
            content=content,
            position_x=position_x,
            position_y=position_y,
            video_time=video_time,
        )
        self.db.add(comment)
        await self.db.flush()
        await self.db.refresh(comment)
        return comment

    async def update(
        self,
        comment_id: UUID,
        content: str,
    ) -> Optional[Comment]:
        """
        Update comment content.

        Args:
            comment_id: Comment UUID.
            content: New content.

        Returns:
            Updated Comment if found, None otherwise.
        """
        await self.db.execute(
            update(Comment).where(Comment.id == comment_id).values(content=content)
        )
        await self.db.flush()
        return await self.get_by_id(comment_id)

    async def delete(self, comment_id: UUID) -> bool:
        """
        Delete a comment.

        Args:
            comment_id: Comment UUID.

        Returns:
            True if deleted, False otherwise.
        """
        result = await self.db.execute(
            delete(Comment).where(Comment.id == comment_id)
        )
        await self.db.flush()
        return result.rowcount > 0

    # Comment Like operations

    async def get_like(self, comment_id: UUID, user_id: UUID) -> Optional[CommentLike]:
        """
        Get comment like by comment and user.

        Args:
            comment_id: Comment UUID.
            user_id: User UUID.

        Returns:
            CommentLike if found, None otherwise.
        """
        result = await self.db.execute(
            select(CommentLike).where(
                CommentLike.comment_id == comment_id,
                CommentLike.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def add_like(self, comment_id: UUID, user_id: UUID) -> CommentLike:
        """
        Add like to a comment.

        Args:
            comment_id: Comment UUID.
            user_id: User UUID.

        Returns:
            Created CommentLike object.
        """
        like = CommentLike(comment_id=comment_id, user_id=user_id)
        self.db.add(like)
        await self.db.flush()
        await self.db.refresh(like)
        return like

    async def remove_like(self, comment_id: UUID, user_id: UUID) -> bool:
        """
        Remove like from a comment.

        Args:
            comment_id: Comment UUID.
            user_id: User UUID.

        Returns:
            True if removed, False otherwise.
        """
        result = await self.db.execute(
            delete(CommentLike).where(
                CommentLike.comment_id == comment_id,
                CommentLike.user_id == user_id,
            )
        )
        await self.db.flush()
        return result.rowcount > 0

    async def count_likes(self, comment_id: UUID) -> int:
        """
        Count likes for a comment.

        Args:
            comment_id: Comment UUID.

        Returns:
            Like count.
        """
        result = await self.db.execute(
            select(func.count(CommentLike.id)).where(
                CommentLike.comment_id == comment_id
            )
        )
        return result.scalar_one()

    async def is_liked_by_user(self, comment_id: UUID, user_id: UUID) -> bool:
        """
        Check if comment is liked by user.

        Args:
            comment_id: Comment UUID.
            user_id: User UUID.

        Returns:
            True if liked, False otherwise.
        """
        result = await self.db.execute(
            select(func.count(CommentLike.id)).where(
                CommentLike.comment_id == comment_id,
                CommentLike.user_id == user_id,
            )
        )
        return result.scalar_one() > 0

    async def get_position_comments(
        self,
        media_id: UUID,
        include_user: bool = True,
    ) -> Sequence[Comment]:
        """
        Get comments with position coordinates for a media.

        Args:
            media_id: Media UUID.
            include_user: Include user relationship.

        Returns:
            Sequence of Comment objects with positions.
        """
        query = select(Comment).where(
            Comment.media_id == media_id,
            Comment.position_x.isnot(None),
            Comment.position_y.isnot(None),
        )

        if include_user:
            query = query.options(joinedload(Comment.user))

        query = query.order_by(Comment.created_at.asc())
        result = await self.db.execute(query)
        return result.unique().scalars().all()

    async def get_video_time_comments(
        self,
        media_id: UUID,
        include_user: bool = True,
    ) -> Sequence[Comment]:
        """
        Get comments with video time for a media.

        Args:
            media_id: Media UUID.
            include_user: Include user relationship.

        Returns:
            Sequence of Comment objects with video time.
        """
        query = select(Comment).where(
            Comment.media_id == media_id,
            Comment.video_time.isnot(None),
        )

        if include_user:
            query = query.options(joinedload(Comment.user))

        query = query.order_by(Comment.video_time.asc())
        result = await self.db.execute(query)
        return result.unique().scalars().all()
