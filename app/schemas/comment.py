"""
Comment Schemas.

コメント関連のPydanticスキーマを定義する。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CommentUserResponse(BaseModel):
    """Schema for comment user response (simplified)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(..., description="ユーザーID")
    username: str = Field(..., description="ユーザー名")
    display_name: Optional[str] = Field(None, description="表示名")


class CommentBase(BaseModel):
    """Base schema for comment data."""

    content: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="コメント本文（上限1000文字）",
    )
    position_x: Optional[float] = Field(
        None,
        ge=0,
        le=100,
        description="画像上のX座標（0-100%）",
    )
    position_y: Optional[float] = Field(
        None,
        ge=0,
        le=100,
        description="画像上のY座標（0-100%）",
    )
    video_time: Optional[int] = Field(
        None,
        ge=0,
        description="動画の再生時間（秒）",
    )


class CommentCreate(CommentBase):
    """Schema for creating a new comment."""

    pass


class CommentUpdate(BaseModel):
    """Schema for updating a comment."""

    content: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="コメント本文（上限1000文字）",
    )


class CommentResponse(BaseModel):
    """Schema for comment response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(..., description="コメントID")
    media_id: UUID = Field(..., description="メディアID")
    user_id: UUID = Field(..., description="投稿者ユーザーID")
    content: str = Field(..., description="コメント本文")
    position_x: Optional[float] = Field(None, description="画像上のX座標")
    position_y: Optional[float] = Field(None, description="画像上のY座標")
    video_time: Optional[int] = Field(None, description="動画の再生時間（秒）")
    created_at: datetime = Field(..., description="作成日時")
    updated_at: datetime = Field(..., description="更新日時")
    user: Optional[CommentUserResponse] = Field(None, description="投稿者情報")
    like_count: int = Field(0, description="いいね数")
    is_liked: bool = Field(False, description="現在ユーザーがいいね済みか")

    @classmethod
    def from_comment(
        cls,
        comment,
        like_count: int = 0,
        is_liked: bool = False,
    ) -> "CommentResponse":
        """
        Create response from Comment model.

        Args:
            comment: Comment model instance.
            like_count: Number of likes.
            is_liked: Whether current user has liked.

        Returns:
            CommentResponse instance.
        """
        user_response = None
        if hasattr(comment, "user") and comment.user:
            user_response = CommentUserResponse.model_validate(comment.user)

        return cls(
            id=comment.id,
            media_id=comment.media_id,
            user_id=comment.user_id,
            content=comment.content,
            position_x=comment.position_x,
            position_y=comment.position_y,
            video_time=comment.video_time,
            created_at=comment.created_at,
            updated_at=comment.updated_at,
            user=user_response,
            like_count=like_count,
            is_liked=is_liked,
        )


class CommentListResponse(BaseModel):
    """Schema for paginated comment list response."""

    comments: list[CommentResponse] = Field(..., description="コメントリスト")
    total: int = Field(..., description="総件数")
    page: int = Field(1, description="現在のページ")
    page_size: int = Field(100, description="ページサイズ")


class CommentLikeResponse(BaseModel):
    """Schema for comment like response."""

    comment_id: UUID = Field(..., description="コメントID")
    liked: bool = Field(..., description="いいね状態")
    like_count: int = Field(..., description="いいね数")


class PositionCommentResponse(BaseModel):
    """Schema for position comment response (for image annotations)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(..., description="コメントID")
    content: str = Field(..., description="コメント本文")
    position_x: float = Field(..., description="X座標")
    position_y: float = Field(..., description="Y座標")
    user: Optional[CommentUserResponse] = Field(None, description="投稿者情報")
    created_at: datetime = Field(..., description="作成日時")


class VideoTimeCommentResponse(BaseModel):
    """Schema for video time comment response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(..., description="コメントID")
    content: str = Field(..., description="コメント本文")
    video_time: int = Field(..., description="動画時間（秒）")
    user: Optional[CommentUserResponse] = Field(None, description="投稿者情報")
    created_at: datetime = Field(..., description="作成日時")
