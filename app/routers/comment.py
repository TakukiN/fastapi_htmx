"""
Comment Router.

コメント関連のAPIエンドポイントを定義する。
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user, get_current_user_optional
from app.middleware.csrf import validate_csrf_token
from app.models.user import User
from app.schemas.comment import (
    CommentCreate,
    CommentLikeResponse,
    CommentListResponse,
    CommentResponse,
    CommentUpdate,
    PositionCommentResponse,
    VideoTimeCommentResponse,
)
from app.schemas.user import MessageResponse
from app.services.comment_service import CommentService

router = APIRouter()


@router.get("/medias/{media_id}/comments", response_model=CommentListResponse)
async def get_media_comments(
    media_id: UUID,
    page: int = Query(1, ge=1, description="ページ番号"),
    page_size: int = Query(100, ge=1, le=100, description="ページサイズ"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
) -> CommentListResponse:
    """
    コメント一覧取得API.

    指定メディアのコメント一覧を取得する。

    Args:
        media_id: メディアID
        page: ページ番号
        page_size: ページサイズ
        db: データベースセッション
        current_user: 現在のユーザー（任意）

    Returns:
        コメント一覧
    """
    comment_service = CommentService(db)
    skip = (page - 1) * page_size

    comments = await comment_service.get_media_comments(
        media_id=media_id,
        skip=skip,
        limit=page_size,
        include_user=True,
        include_likes=True,
    )

    total = await comment_service.count_media_comments(media_id)

    # Build response with like info
    comment_responses = []
    for comment in comments:
        like_count = await comment_service.get_like_count(comment.id)
        is_liked = False
        if current_user:
            is_liked = await comment_service.is_liked_by_user(comment.id, current_user.id)

        comment_responses.append(
            CommentResponse.from_comment(comment, like_count=like_count, is_liked=is_liked)
        )

    return CommentListResponse(
        comments=comment_responses,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/medias/{media_id}/comments", response_model=CommentResponse, status_code=201)
async def create_comment(
    media_id: UUID,
    data: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> CommentResponse:
    """
    コメント投稿API.

    指定メディアにコメントを投稿する。

    Args:
        media_id: メディアID
        data: コメントデータ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        作成されたコメント

    Raises:
        ValidationError: バリデーションエラー
    """
    comment_service = CommentService(db)
    comment = await comment_service.create_comment(
        media_id=media_id,
        user=current_user,
        content=data.content,
        position_x=data.position_x,
        position_y=data.position_y,
        video_time=data.video_time,
    )

    return CommentResponse.from_comment(comment, like_count=0, is_liked=False)


@router.get("/comments/{comment_id}", response_model=CommentResponse)
async def get_comment(
    comment_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
) -> CommentResponse:
    """
    コメント詳細取得API.

    指定コメントの詳細を取得する。

    Args:
        comment_id: コメントID
        db: データベースセッション
        current_user: 現在のユーザー（任意）

    Returns:
        コメント詳細

    Raises:
        NotFoundError: コメントが見つからない場合
    """
    comment_service = CommentService(db)
    comment = await comment_service.get_comment(
        comment_id, include_user=True, include_likes=True
    )

    like_count = await comment_service.get_like_count(comment.id)
    is_liked = False
    if current_user:
        is_liked = await comment_service.is_liked_by_user(comment.id, current_user.id)

    return CommentResponse.from_comment(comment, like_count=like_count, is_liked=is_liked)


@router.put("/comments/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: UUID,
    data: CommentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> CommentResponse:
    """
    コメント更新API.

    指定コメントの内容を更新する。

    Args:
        comment_id: コメントID
        data: 更新データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        更新されたコメント

    Raises:
        NotFoundError: コメントが見つからない場合
        ForbiddenError: 編集権限がない場合
        ValidationError: バリデーションエラー
    """
    comment_service = CommentService(db)
    comment = await comment_service.update_comment(
        comment_id=comment_id,
        user=current_user,
        content=data.content,
    )

    like_count = await comment_service.get_like_count(comment.id)
    is_liked = await comment_service.is_liked_by_user(comment.id, current_user.id)

    return CommentResponse.from_comment(comment, like_count=like_count, is_liked=is_liked)


@router.delete("/comments/{comment_id}", response_model=MessageResponse)
async def delete_comment(
    comment_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> MessageResponse:
    """
    コメント削除API.

    指定コメントを削除する。

    Args:
        comment_id: コメントID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        削除成功メッセージ

    Raises:
        NotFoundError: コメントが見つからない場合
        ForbiddenError: 削除権限がない場合
    """
    comment_service = CommentService(db)
    await comment_service.delete_comment(comment_id=comment_id, user=current_user)

    return MessageResponse(message="コメントを削除しました")


@router.post("/comments/{comment_id}/like", response_model=CommentLikeResponse)
async def like_comment(
    comment_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> CommentLikeResponse:
    """
    コメントいいねAPI.

    指定コメントにいいねする。

    Args:
        comment_id: コメントID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        いいね状態

    Raises:
        NotFoundError: コメントが見つからない場合
    """
    comment_service = CommentService(db)
    await comment_service.like_comment(comment_id=comment_id, user=current_user)
    like_count = await comment_service.get_like_count(comment_id)

    return CommentLikeResponse(
        comment_id=comment_id,
        liked=True,
        like_count=like_count,
    )


@router.delete("/comments/{comment_id}/like", response_model=CommentLikeResponse)
async def unlike_comment(
    comment_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> CommentLikeResponse:
    """
    コメントいいね解除API.

    指定コメントのいいねを解除する。

    Args:
        comment_id: コメントID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        いいね状態

    Raises:
        NotFoundError: コメントが見つからない場合
    """
    comment_service = CommentService(db)
    await comment_service.unlike_comment(comment_id=comment_id, user=current_user)
    like_count = await comment_service.get_like_count(comment_id)

    return CommentLikeResponse(
        comment_id=comment_id,
        liked=False,
        like_count=like_count,
    )


@router.get(
    "/medias/{media_id}/comments/positions",
    response_model=list[PositionCommentResponse],
)
async def get_position_comments(
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> list[PositionCommentResponse]:
    """
    位置指定コメント取得API.

    指定メディアの位置座標付きコメント一覧を取得する。
    画像上のアノテーション表示用。

    Args:
        media_id: メディアID
        db: データベースセッション

    Returns:
        位置指定コメント一覧
    """
    comment_service = CommentService(db)
    comments = await comment_service.get_position_comments(media_id, include_user=True)

    return [
        PositionCommentResponse(
            id=c.id,
            content=c.content,
            position_x=c.position_x,
            position_y=c.position_y,
            user=c.user,
            created_at=c.created_at,
        )
        for c in comments
    ]


@router.get(
    "/medias/{media_id}/comments/video-times",
    response_model=list[VideoTimeCommentResponse],
)
async def get_video_time_comments(
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> list[VideoTimeCommentResponse]:
    """
    動画時間紐づけコメント取得API.

    指定メディアの動画時間付きコメント一覧を取得する。
    動画プレイヤーでのタイムライン表示用。

    Args:
        media_id: メディアID
        db: データベースセッション

    Returns:
        動画時間紐づけコメント一覧
    """
    comment_service = CommentService(db)
    comments = await comment_service.get_video_time_comments(media_id, include_user=True)

    return [
        VideoTimeCommentResponse(
            id=c.id,
            content=c.content,
            video_time=c.video_time,
            user=c.user,
            created_at=c.created_at,
        )
        for c in comments
    ]
