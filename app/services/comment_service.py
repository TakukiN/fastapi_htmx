"""
Comment Service.

コメント関連のビジネスロジックを提供する。
"""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.models.comment import Comment
from app.models.comment_like import CommentLike
from app.models.user import User
from app.repositories.comment_repository import CommentRepository


# Constants
MAX_COMMENT_LENGTH = 1000


class CommentService:
    """
    Service for comment operations.

    Handles comment CRUD, likes, and validation.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize CommentService.

        Args:
            db: Async database session.
        """
        self.db = db
        self.comment_repo = CommentRepository(db)

    async def get_comment(
        self,
        comment_id: UUID,
        include_user: bool = False,
        include_likes: bool = False,
    ) -> Comment:
        """
        Get comment by ID.

        Args:
            comment_id: Comment UUID.
            include_user: Include user relationship.
            include_likes: Include likes relationship.

        Returns:
            Comment object.

        Raises:
            NotFoundError: If comment not found.
        """
        comment = await self.comment_repo.get_by_id(
            comment_id,
            include_user=include_user,
            include_likes=include_likes,
        )
        if not comment:
            raise NotFoundError("コメント", str(comment_id))
        return comment

    async def get_media_comments(
        self,
        media_id: UUID,
        skip: int = 0,
        limit: int = 100,
        include_user: bool = True,
        include_likes: bool = False,
    ) -> Sequence[Comment]:
        """
        Get comments for a media.

        Args:
            media_id: Media UUID.
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            include_user: Include user relationship.
            include_likes: Include likes relationship.

        Returns:
            Sequence of Comment objects.
        """
        return await self.comment_repo.get_by_media_id(
            media_id,
            skip=skip,
            limit=limit,
            include_user=include_user,
            include_likes=include_likes,
        )

    async def get_user_comments(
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
        return await self.comment_repo.get_by_user_id(user_id, skip=skip, limit=limit)

    async def count_media_comments(self, media_id: UUID) -> int:
        """
        Count comments for a media.

        Args:
            media_id: Media UUID.

        Returns:
            Comment count.
        """
        return await self.comment_repo.count_by_media_id(media_id)

    async def create_comment(
        self,
        media_id: UUID,
        user: User,
        content: str,
        position_x: Optional[float] = None,
        position_y: Optional[float] = None,
        video_time: Optional[int] = None,
    ) -> Comment:
        """
        Create a new comment.

        Args:
            media_id: Media UUID.
            user: User creating the comment.
            content: Comment content.
            position_x: X coordinate on image (0-100%).
            position_y: Y coordinate on image (0-100%).
            video_time: Video playback time in seconds.

        Returns:
            Created Comment object.

        Raises:
            ValidationError: If validation fails.
        """
        # Validate content
        self._validate_content(content)

        # Validate position coordinates
        if position_x is not None or position_y is not None:
            self._validate_position(position_x, position_y)

        # Validate video time
        if video_time is not None:
            self._validate_video_time(video_time)

        return await self.comment_repo.create(
            media_id=media_id,
            user_id=user.id,
            content=content,
            position_x=position_x,
            position_y=position_y,
            video_time=video_time,
        )

    async def update_comment(
        self,
        comment_id: UUID,
        user: User,
        content: str,
    ) -> Comment:
        """
        Update comment content.

        Args:
            comment_id: Comment UUID.
            user: User updating the comment.
            content: New content.

        Returns:
            Updated Comment object.

        Raises:
            NotFoundError: If comment not found.
            ForbiddenError: If user is not the comment owner.
            ValidationError: If validation fails.
        """
        comment = await self.get_comment(comment_id)

        # Check ownership
        if comment.user_id != user.id and not user.is_admin:
            raise ForbiddenError("このコメントを編集する権限がありません")

        # Validate content
        self._validate_content(content)

        updated = await self.comment_repo.update(comment_id, content)
        if not updated:
            raise NotFoundError("コメント", str(comment_id))
        return updated

    async def delete_comment(
        self,
        comment_id: UUID,
        user: User,
    ) -> bool:
        """
        Delete a comment.

        Args:
            comment_id: Comment UUID.
            user: User deleting the comment.

        Returns:
            True if deleted.

        Raises:
            NotFoundError: If comment not found.
            ForbiddenError: If user is not the comment owner or admin.
        """
        comment = await self.get_comment(comment_id)

        # Check ownership (admin can delete any comment)
        if comment.user_id != user.id and not user.is_admin:
            raise ForbiddenError("このコメントを削除する権限がありません")

        return await self.comment_repo.delete(comment_id)

    async def like_comment(
        self,
        comment_id: UUID,
        user: User,
    ) -> CommentLike:
        """
        Like a comment.

        Args:
            comment_id: Comment UUID.
            user: User liking the comment.

        Returns:
            CommentLike object.

        Raises:
            NotFoundError: If comment not found.
        """
        # Verify comment exists
        await self.get_comment(comment_id)

        # Check if already liked
        existing = await self.comment_repo.get_like(comment_id, user.id)
        if existing:
            return existing

        return await self.comment_repo.add_like(comment_id, user.id)

    async def unlike_comment(
        self,
        comment_id: UUID,
        user: User,
    ) -> bool:
        """
        Unlike a comment.

        Args:
            comment_id: Comment UUID.
            user: User unliking the comment.

        Returns:
            True if unliked, False if wasn't liked.

        Raises:
            NotFoundError: If comment not found.
        """
        # Verify comment exists
        await self.get_comment(comment_id)

        return await self.comment_repo.remove_like(comment_id, user.id)

    async def is_liked_by_user(
        self,
        comment_id: UUID,
        user_id: UUID,
    ) -> bool:
        """
        Check if comment is liked by user.

        Args:
            comment_id: Comment UUID.
            user_id: User UUID.

        Returns:
            True if liked, False otherwise.
        """
        return await self.comment_repo.is_liked_by_user(comment_id, user_id)

    async def get_like_count(self, comment_id: UUID) -> int:
        """
        Get like count for a comment.

        Args:
            comment_id: Comment UUID.

        Returns:
            Like count.
        """
        return await self.comment_repo.count_likes(comment_id)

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
        return await self.comment_repo.get_position_comments(
            media_id, include_user=include_user
        )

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
        return await self.comment_repo.get_video_time_comments(
            media_id, include_user=include_user
        )

    def _validate_content(self, content: str) -> None:
        """
        Validate comment content.

        Args:
            content: Comment content.

        Raises:
            ValidationError: If validation fails.
        """
        if not content or not content.strip():
            raise ValidationError("コメント内容を入力してください")

        if len(content) > MAX_COMMENT_LENGTH:
            raise ValidationError(
                f"コメントは{MAX_COMMENT_LENGTH}文字以内で入力してください"
            )

    def _validate_position(
        self,
        position_x: Optional[float],
        position_y: Optional[float],
    ) -> None:
        """
        Validate position coordinates.

        Args:
            position_x: X coordinate (0-100%).
            position_y: Y coordinate (0-100%).

        Raises:
            ValidationError: If validation fails.
        """
        if position_x is None or position_y is None:
            raise ValidationError("位置座標はX, Y両方を指定してください")

        if not (0 <= position_x <= 100):
            raise ValidationError("X座標は0〜100の範囲で指定してください")

        if not (0 <= position_y <= 100):
            raise ValidationError("Y座標は0〜100の範囲で指定してください")

    def _validate_video_time(self, video_time: int) -> None:
        """
        Validate video time.

        Args:
            video_time: Video playback time in seconds.

        Raises:
            ValidationError: If validation fails.
        """
        if video_time < 0:
            raise ValidationError("動画時間は0以上を指定してください")
