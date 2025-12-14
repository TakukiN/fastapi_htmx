"""
Social Router.

いいね・お気に入り関連のAPIエンドポイント定義。
"""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.schemas.media import MediaListResponse, MediaResponse
from app.schemas.social import (
    SocialStatsResponse,
    ToggleFavoriteResponse,
    ToggleLikeResponse,
    ViewRecordResponse,
)
from app.services.social_service import SocialService

router = APIRouter(prefix="/api/social", tags=["social"])


# ============== Like Endpoints ==============


@router.post("/likes/{media_id}/toggle", response_model=ToggleLikeResponse)
async def toggle_like(
    media_id: UUID,
    user_id: UUID = Query(..., description="ユーザーID"),
    db: AsyncSession = Depends(get_db),
) -> ToggleLikeResponse:
    """
    Toggle like on a media.

    Args:
        media_id: Media UUID.
        user_id: User UUID.
        db: Database session.

    Returns:
        Toggle result with current like status and count.
    """
    social_service = SocialService(db)

    is_liked = await social_service.toggle_like(user_id, media_id)
    like_count = await social_service.get_like_count(media_id)

    return ToggleLikeResponse(
        media_id=media_id,
        is_liked=is_liked,
        like_count=like_count,
    )


@router.post("/likes/{media_id}", response_model=ToggleLikeResponse)
async def add_like(
    media_id: UUID,
    user_id: UUID = Query(..., description="ユーザーID"),
    db: AsyncSession = Depends(get_db),
) -> ToggleLikeResponse:
    """
    Add like to a media.

    Args:
        media_id: Media UUID.
        user_id: User UUID.
        db: Database session.

    Returns:
        Like result with current status and count.
    """
    social_service = SocialService(db)

    await social_service.add_like(user_id, media_id)
    like_count = await social_service.get_like_count(media_id)

    return ToggleLikeResponse(
        media_id=media_id,
        is_liked=True,
        like_count=like_count,
    )


@router.delete("/likes/{media_id}", response_model=ToggleLikeResponse)
async def remove_like(
    media_id: UUID,
    user_id: UUID = Query(..., description="ユーザーID"),
    db: AsyncSession = Depends(get_db),
) -> ToggleLikeResponse:
    """
    Remove like from a media.

    Args:
        media_id: Media UUID.
        user_id: User UUID.
        db: Database session.

    Returns:
        Unlike result with current status and count.
    """
    social_service = SocialService(db)

    await social_service.remove_like(user_id, media_id)
    like_count = await social_service.get_like_count(media_id)

    return ToggleLikeResponse(
        media_id=media_id,
        is_liked=False,
        like_count=like_count,
    )


@router.get("/likes/{media_id}/status")
async def get_like_status(
    media_id: UUID,
    user_id: UUID = Query(..., description="ユーザーID"),
    db: AsyncSession = Depends(get_db),
) -> ToggleLikeResponse:
    """
    Get like status for a media.

    Args:
        media_id: Media UUID.
        user_id: User UUID.
        db: Database session.

    Returns:
        Current like status and count.
    """
    social_service = SocialService(db)

    is_liked = await social_service.is_liked(user_id, media_id)
    like_count = await social_service.get_like_count(media_id)

    return ToggleLikeResponse(
        media_id=media_id,
        is_liked=is_liked,
        like_count=like_count,
    )


# ============== Favorite Endpoints ==============


@router.post("/favorites/{media_id}/toggle", response_model=ToggleFavoriteResponse)
async def toggle_favorite(
    media_id: UUID,
    user_id: UUID = Query(..., description="ユーザーID"),
    db: AsyncSession = Depends(get_db),
) -> ToggleFavoriteResponse:
    """
    Toggle favorite on a media.

    Args:
        media_id: Media UUID.
        user_id: User UUID.
        db: Database session.

    Returns:
        Toggle result with current favorite status and count.
    """
    social_service = SocialService(db)

    is_favorited = await social_service.toggle_favorite(user_id, media_id)
    favorite_count = await social_service.get_favorite_count(media_id)

    return ToggleFavoriteResponse(
        media_id=media_id,
        is_favorited=is_favorited,
        favorite_count=favorite_count,
    )


@router.post("/favorites/{media_id}", response_model=ToggleFavoriteResponse)
async def add_favorite(
    media_id: UUID,
    user_id: UUID = Query(..., description="ユーザーID"),
    db: AsyncSession = Depends(get_db),
) -> ToggleFavoriteResponse:
    """
    Add media to favorites.

    Args:
        media_id: Media UUID.
        user_id: User UUID.
        db: Database session.

    Returns:
        Favorite result with current status and count.
    """
    social_service = SocialService(db)

    await social_service.add_favorite(user_id, media_id)
    favorite_count = await social_service.get_favorite_count(media_id)

    return ToggleFavoriteResponse(
        media_id=media_id,
        is_favorited=True,
        favorite_count=favorite_count,
    )


@router.delete("/favorites/{media_id}", response_model=ToggleFavoriteResponse)
async def remove_favorite(
    media_id: UUID,
    user_id: UUID = Query(..., description="ユーザーID"),
    db: AsyncSession = Depends(get_db),
) -> ToggleFavoriteResponse:
    """
    Remove media from favorites.

    Args:
        media_id: Media UUID.
        user_id: User UUID.
        db: Database session.

    Returns:
        Unfavorite result with current status and count.
    """
    social_service = SocialService(db)

    await social_service.remove_favorite(user_id, media_id)
    favorite_count = await social_service.get_favorite_count(media_id)

    return ToggleFavoriteResponse(
        media_id=media_id,
        is_favorited=False,
        favorite_count=favorite_count,
    )


@router.get("/favorites/{media_id}/status")
async def get_favorite_status(
    media_id: UUID,
    user_id: UUID = Query(..., description="ユーザーID"),
    db: AsyncSession = Depends(get_db),
) -> ToggleFavoriteResponse:
    """
    Get favorite status for a media.

    Args:
        media_id: Media UUID.
        user_id: User UUID.
        db: Database session.

    Returns:
        Current favorite status and count.
    """
    social_service = SocialService(db)

    is_favorited = await social_service.is_favorited(user_id, media_id)
    favorite_count = await social_service.get_favorite_count(media_id)

    return ToggleFavoriteResponse(
        media_id=media_id,
        is_favorited=is_favorited,
        favorite_count=favorite_count,
    )


@router.get("/favorites", response_model=MediaListResponse)
async def get_user_favorites(
    user_id: UUID = Query(..., description="ユーザーID"),
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="取得件数",
    ),
    db: AsyncSession = Depends(get_db),
) -> MediaListResponse:
    """
    Get user's favorite media list.

    Args:
        user_id: User UUID.
        skip: Records to skip.
        limit: Maximum records.
        db: Database session.

    Returns:
        Paginated list of favorite media.
    """
    social_service = SocialService(db)

    items = await social_service.get_user_favorites(
        user_id=user_id,
        skip=skip,
        limit=limit,
    )
    total = await social_service.get_user_favorites_count(user_id)

    return MediaListResponse(
        items=[MediaResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


# ============== Social Stats Endpoints ==============


@router.get("/stats/{media_id}", response_model=SocialStatsResponse)
async def get_social_stats(
    media_id: UUID,
    user_id: UUID = Query(None, description="ユーザーID（任意）"),
    db: AsyncSession = Depends(get_db),
) -> SocialStatsResponse:
    """
    Get social statistics for a media.

    Args:
        media_id: Media UUID.
        user_id: Optional user UUID for checking user-specific states.
        db: Database session.

    Returns:
        Social statistics including counts and user-specific states.
    """
    social_service = SocialService(db)

    stats = await social_service.get_media_social_stats(
        media_id=media_id,
        user_id=user_id,
    )

    return SocialStatsResponse(
        media_id=media_id,
        like_count=stats["like_count"],
        favorite_count=stats["favorite_count"],
        is_liked=stats["is_liked"],
        is_favorited=stats["is_favorited"],
    )


# ============== View Count Endpoints ==============


@router.post("/views/{media_id}", response_model=ViewRecordResponse)
async def record_view(
    media_id: UUID,
    user_id: UUID = Query(..., description="ユーザーID"),
    db: AsyncSession = Depends(get_db),
) -> ViewRecordResponse:
    """
    Record a view on a media.

    View counting rules:
    - Same user's consecutive views within 1 hour are not counted
    - Owner's views are not counted

    Args:
        media_id: Media UUID.
        user_id: User UUID.
        db: Database session.

    Returns:
        View record result.
    """
    social_service = SocialService(db)

    view_counted = await social_service.record_view(user_id, media_id)

    # Get updated view count from media
    media = await social_service._verify_media_exists(media_id)

    return ViewRecordResponse(
        media_id=media_id,
        view_counted=view_counted,
        view_count=media.view_count,
    )
