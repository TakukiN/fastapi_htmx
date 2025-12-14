"""
YouTube Router.

YouTube連携のAPIエンドポイント定義。
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import AlreadyExistsError, ValidationError
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.youtube import (
    YouTubePreviewRequest,
    YouTubeRegisterRequest,
    YouTubeRegisterResponse,
    YouTubeVideoInfoResponse,
)
from app.services.media_service import MediaService
from app.services.youtube_service import YouTubeService

router = APIRouter(prefix="/api/youtube", tags=["youtube"])


@router.post("/preview", response_model=YouTubeVideoInfoResponse)
async def preview_youtube_video(
    data: YouTubePreviewRequest,
    current_user: User = Depends(get_current_user),
) -> YouTubeVideoInfoResponse:
    """
    Preview YouTube video information without registering.

    Args:
        data: YouTube preview request with URL.
        current_user: Current authenticated user.

    Returns:
        YouTube video information.

    Raises:
        ValidationError: If URL is invalid or video not found.
    """
    youtube_service = YouTubeService()

    # Extract video ID
    try:
        video_id = youtube_service.extract_video_id(data.url)
    except Exception:
        raise ValidationError("有効なYouTube URLではありません")

    # Check if video exists
    if not await youtube_service.validate_video_exists(video_id):
        raise ValidationError("YouTube動画が見つかりません。URLを確認してください")

    # Get video info
    video_info = await youtube_service.get_video_info(video_id)

    # Parse duration if available
    duration_seconds = None
    duration_formatted = None
    if video_info.duration:
        duration_seconds = youtube_service.parse_duration(video_info.duration)
        duration_formatted = youtube_service.format_duration(duration_seconds)

    return YouTubeVideoInfoResponse(
        video_id=video_info.video_id,
        title=video_info.title,
        description=video_info.description,
        thumbnail_url=video_info.thumbnail_url,
        channel_title=video_info.channel_title,
        published_at=video_info.published_at,
        duration=video_info.duration,
        duration_seconds=duration_seconds,
        duration_formatted=duration_formatted,
        embed_url=youtube_service.get_embed_url(video_id),
        watch_url=youtube_service.get_watch_url(video_id),
    )


@router.post("/register", response_model=YouTubeRegisterResponse, status_code=201)
async def register_youtube_video(
    data: YouTubeRegisterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> YouTubeRegisterResponse:
    """
    Register a YouTube video as media.

    Args:
        data: YouTube registration request with URL and optional title/description.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Registered media information.

    Raises:
        ValidationError: If URL is invalid or video not found.
        AlreadyExistsError: If video is already registered.
    """
    youtube_service = YouTubeService()
    media_service = MediaService(db)

    # Extract video ID
    try:
        video_id = youtube_service.extract_video_id(data.url)
    except Exception:
        raise ValidationError("有効なYouTube URLではありません")

    # Check if already registered
    existing = await media_service.get_media_by_youtube_id(video_id)
    if existing:
        raise AlreadyExistsError("YouTube動画", "Video ID")

    # Validate video exists
    if not await youtube_service.validate_video_exists(video_id):
        raise ValidationError("YouTube動画が見つかりません。URLを確認してください")

    # Get video info
    video_info = await youtube_service.get_video_info(video_id)

    # Use provided title/description or fall back to fetched info
    title = data.title or video_info.title
    description = data.description or video_info.description

    # Create media record
    media = await media_service.create_media(
        user_id=current_user.id,
        media_type="youtube",
        youtube_url=youtube_service.get_watch_url(video_id),
        youtube_video_id=video_id,
        title=title,
        description=description,
        thumbnail_path=video_info.thumbnail_url,
    )
    await db.commit()
    await db.refresh(media)

    return YouTubeRegisterResponse(
        id=media.id,
        video_id=video_id,
        title=media.title or "",
        description=media.description,
        thumbnail_url=video_info.thumbnail_url,
        youtube_url=media.youtube_url or "",
        embed_url=youtube_service.get_embed_url(video_id),
        channel_title=video_info.channel_title,
        created_at=media.created_at,
    )


@router.get("/{video_id}/info", response_model=YouTubeVideoInfoResponse)
async def get_youtube_video_info(
    video_id: str,
    current_user: User = Depends(get_current_user),
) -> YouTubeVideoInfoResponse:
    """
    Get YouTube video information by video ID.

    Args:
        video_id: YouTube video ID (11 characters).
        current_user: Current authenticated user.

    Returns:
        YouTube video information.

    Raises:
        ValidationError: If video ID is invalid or video not found.
    """
    youtube_service = YouTubeService()

    # Validate video ID format
    if len(video_id) != 11:
        raise ValidationError("無効なVideo IDです。Video IDは11文字です")

    # Check if video exists
    if not await youtube_service.validate_video_exists(video_id):
        raise ValidationError("YouTube動画が見つかりません")

    # Get video info
    video_info = await youtube_service.get_video_info(video_id)

    # Parse duration if available
    duration_seconds = None
    duration_formatted = None
    if video_info.duration:
        duration_seconds = youtube_service.parse_duration(video_info.duration)
        duration_formatted = youtube_service.format_duration(duration_seconds)

    return YouTubeVideoInfoResponse(
        video_id=video_info.video_id,
        title=video_info.title,
        description=video_info.description,
        thumbnail_url=video_info.thumbnail_url,
        channel_title=video_info.channel_title,
        published_at=video_info.published_at,
        duration=video_info.duration,
        duration_seconds=duration_seconds,
        duration_formatted=duration_formatted,
        embed_url=youtube_service.get_embed_url(video_id),
        watch_url=youtube_service.get_watch_url(video_id),
    )


@router.get("/{video_id}/embed-html")
async def get_youtube_embed_html(
    video_id: str,
    width: int = 560,
    height: int = 315,
    current_user: Optional[User] = Depends(get_current_user),
) -> dict:
    """
    Get YouTube embed HTML code.

    Args:
        video_id: YouTube video ID.
        width: Embed width in pixels.
        height: Embed height in pixels.
        current_user: Current authenticated user.

    Returns:
        Dictionary with embed HTML.
    """
    youtube_service = YouTubeService()

    # Validate video ID format
    if len(video_id) != 11:
        raise ValidationError("無効なVideo IDです")

    embed_url = youtube_service.get_embed_url(video_id)
    embed_html = f'<iframe width="{width}" height="{height}" src="{embed_url}" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>'

    return {
        "video_id": video_id,
        "embed_url": embed_url,
        "embed_html": embed_html,
        "width": width,
        "height": height,
    }
