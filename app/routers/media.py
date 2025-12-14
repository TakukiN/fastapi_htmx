"""
Media Router.

メディア関連のAPIエンドポイント定義。
"""

import os
import shutil
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Header, Query, Request, UploadFile, Form
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.exceptions import InvalidParameterError, NotFoundError, ValidationError
from app.middleware.auth import get_current_user, get_current_user_optional
from app.models.user import User
from app.schemas.media import (
    MediaBulkCreateResponse,
    MediaCreate,
    MediaCreateBulk,
    MediaDetailResponse,
    MediaListResponse,
    MediaResponse,
    MediaUpdate,
    ShareUrlResponse,
)
from app.services.media_service import MediaService
from app.utils.file_handler import (
    get_media_type,
    scan_directory,
    validate_file_path,
)
from app.utils.metadata_extractor import extract_metadata
from app.utils.thumbnail_generator import generate_thumbnail

router = APIRouter(prefix="/api/medias", tags=["medias"])

# Separate router for upload endpoints (to ensure correct route ordering)
upload_router = APIRouter(prefix="/api/medias", tags=["medias"])


# Allowed file extensions
ALLOWED_EXTENSIONS = {
    "image": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tiff", ".tif"},
    "video": {".mp4", ".mov", ".avi", ".mkv", ".webm", ".wmv", ".flv"},
}

# Upload directory (relative to project root)
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")


def _get_file_extension(filename: str) -> str:
    """Get lowercase file extension."""
    return os.path.splitext(filename)[1].lower()


def _get_media_type_from_extension(ext: str) -> Optional[str]:
    """Determine media type from file extension."""
    if ext in ALLOWED_EXTENSIONS["image"]:
        return "image"
    elif ext in ALLOWED_EXTENSIONS["video"]:
        return "video"
    return None


@upload_router.post("/upload", response_model=MediaResponse, status_code=201)
async def upload_media(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    tag_names: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MediaResponse:
    """
    Upload a media file (image or video).

    Args:
        file: The uploaded file.
        title: Optional title for the media.
        description: Optional description.
        tag_names: Comma-separated tag names.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Created media.
    """
    # Validate file extension
    ext = _get_file_extension(file.filename)
    media_type = _get_media_type_from_extension(ext)

    if not media_type:
        raise ValidationError(
            f"サポートされていないファイル形式です。対応形式: {', '.join(ALLOWED_EXTENSIONS['image'] | ALLOWED_EXTENSIONS['video'])}"
        )

    # Create upload directory if not exists
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    # Generate unique filename
    unique_id = uuid4().hex[:12]
    safe_filename = f"{unique_id}{ext}"
    file_path = os.path.join(UPLOAD_DIR, safe_filename)

    # Save file
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise ValidationError(f"ファイルの保存に失敗しました: {str(e)}")
    finally:
        file.file.close()

    # Extract metadata
    metadata = extract_metadata(file_path)
    shot_at = metadata.shot_at if metadata else None

    # Generate thumbnail
    thumbnail_path = generate_thumbnail(file_path)

    # Create media record
    media_service = MediaService(db)
    media = await media_service.create_media(
        user_id=current_user.id,
        media_type=media_type,
        file_path=file_path,
        title=title or os.path.splitext(file.filename)[0],
        description=description,
        thumbnail_path=thumbnail_path,
        shot_at=shot_at,
    )

    # Add tags if provided
    if tag_names:
        tags = [t.strip() for t in tag_names.split(",") if t.strip()]
        for tag_name in tags[:20]:  # Limit to 20 tags
            await media_service.add_tag(media.id, tag_name)

    return MediaResponse.model_validate(media)


@upload_router.post("/upload/multiple", status_code=201)
async def upload_multiple_media(
    files: list[UploadFile] = File(...),
    tag_names: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    Upload multiple media files at once.

    Args:
        files: List of uploaded files.
        tag_names: Comma-separated tag names (applied to all files).
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Upload results summary.
    """
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    media_service = MediaService(db)

    results = {
        "success": [],
        "failed": [],
        "total": len(files),
    }

    tags = []
    if tag_names:
        tags = [t.strip() for t in tag_names.split(",") if t.strip()][:20]

    for file in files:
        try:
            ext = _get_file_extension(file.filename)
            media_type = _get_media_type_from_extension(ext)

            if not media_type:
                results["failed"].append({
                    "filename": file.filename,
                    "error": "サポートされていないファイル形式",
                })
                continue

            # Generate unique filename
            unique_id = uuid4().hex[:12]
            safe_filename = f"{unique_id}{ext}"
            file_path = os.path.join(UPLOAD_DIR, safe_filename)

            # Save file
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            file.file.close()

            # Extract metadata
            metadata = extract_metadata(file_path)
            shot_at = metadata.shot_at if metadata else None

            # Generate thumbnail
            thumbnail_path = generate_thumbnail(file_path)

            # Create media record
            media = await media_service.create_media(
                user_id=current_user.id,
                media_type=media_type,
                file_path=file_path,
                title=os.path.splitext(file.filename)[0],
                thumbnail_path=thumbnail_path,
                shot_at=shot_at,
            )

            # Add tags
            for tag_name in tags:
                await media_service.add_tag(media.id, tag_name)

            results["success"].append({
                "id": str(media.id),
                "filename": file.filename,
            })

        except Exception as e:
            results["failed"].append({
                "filename": file.filename,
                "error": str(e),
            })

    return results


@router.get("", response_model=MediaListResponse)
async def list_medias(
    request: Request,
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE, description="取得件数"),
    media_type: Optional[str] = Query(None, description="メディア種別フィルタ"),
    user_id: Optional[UUID] = Query(None, description="ユーザーIDフィルタ"),
    order_by: str = Query("created_at", description="ソートキー"),
    order_desc: bool = Query(True, description="降順ソート"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
    hx_request: Optional[str] = Header(None, alias="HX-Request"),
) -> MediaListResponse:
    """
    Get paginated list of media.

    Args:
        request: FastAPI request.
        skip: Number of records to skip.
        limit: Maximum number of records.
        media_type: Filter by media type (image/video/youtube).
        user_id: Filter by user ID.
        order_by: Sort field.
        order_desc: Sort descending.
        db: Database session.
        current_user: Current authenticated user (optional).
        hx_request: HTMX request header.

    Returns:
        Paginated media list.
    """
    media_service = MediaService(db)

    # Validate media_type
    if media_type and media_type not in ("image", "video", "youtube"):
        raise InvalidParameterError("media_type", "image, video, youtube のいずれかを指定してください")

    items = await media_service.get_media_list(
        skip=skip,
        limit=limit,
        media_type=media_type,
        user_id=user_id,
        order_by=order_by,
        order_desc=order_desc,
    )
    total = await media_service.get_media_count(user_id=user_id, media_type=media_type)

    return MediaListResponse(
        items=[MediaResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{media_id}", response_model=MediaDetailResponse)
async def get_media(
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
) -> MediaDetailResponse:
    """
    Get media detail by ID.

    Args:
        media_id: Media UUID.
        db: Database session.
        current_user: Current authenticated user (optional).

    Returns:
        Media detail with tags.
    """
    media_service = MediaService(db)
    media = await media_service.get_media(media_id, include_tags=True, include_social=True)

    response = MediaDetailResponse.model_validate(media)
    response.like_count = len(media.likes) if media.likes else 0
    response.favorite_count = len(media.favorites) if media.favorites else 0
    return response


@router.post("", response_model=MediaResponse, status_code=201)
async def create_media(
    data: MediaCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MediaResponse:
    """
    Create a new media (single file path registration).

    Args:
        data: Media creation data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Created media.
    """
    media_service = MediaService(db)

    # Validate: at least one of file_path or youtube_url required
    if not data.file_path and not data.youtube_url:
        raise ValidationError("file_path または youtube_url のいずれかは必須です")

    media_type = None
    youtube_video_id = None
    thumbnail_path = None
    shot_at = data.shot_at

    if data.file_path:
        # Validate file path
        if not validate_file_path(data.file_path):
            raise ValidationError("無効なファイルパスです。ファイルが存在するか確認してください")

        # Determine media type from file
        media_type = get_media_type(data.file_path)
        if media_type == "unknown":
            raise ValidationError("サポートされていないファイル形式です")

        # Extract metadata
        metadata = extract_metadata(data.file_path)
        if metadata and metadata.shot_at and not shot_at:
            shot_at = metadata.shot_at

        # Generate thumbnail
        thumbnail_path = generate_thumbnail(data.file_path)

    elif data.youtube_url:
        media_type = "youtube"
        # Extract YouTube video ID from URL
        youtube_video_id = _extract_youtube_video_id(data.youtube_url)
        if not youtube_video_id:
            raise ValidationError("無効なYouTube URLです")

    media = await media_service.create_media(
        user_id=current_user.id,
        media_type=media_type,
        file_path=data.file_path,
        youtube_url=data.youtube_url,
        youtube_video_id=youtube_video_id,
        title=data.title,
        description=data.description,
        thumbnail_path=thumbnail_path,
        shot_at=shot_at,
    )

    return MediaResponse.model_validate(media)


@router.post("/bulk", response_model=MediaBulkCreateResponse, status_code=201)
async def create_media_bulk(
    data: MediaCreateBulk,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MediaBulkCreateResponse:
    """
    Bulk register media from a directory.

    Args:
        data: Bulk creation data with directory path.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Bulk creation result.
    """
    media_service = MediaService(db)

    # Scan directory for media files
    file_paths = scan_directory(
        data.directory_path,
        recursive=data.recursive,
    )

    if not file_paths:
        raise ValidationError("指定されたディレクトリに有効なメディアファイルが見つかりませんでした")

    # Limit bulk registration
    max_bulk = 10000
    if len(file_paths) > max_bulk:
        raise ValidationError(f"一度に登録できるファイル数は {max_bulk} 件までです")

    created_ids = []
    skipped_count = 0
    errors = []

    for file_path in file_paths:
        try:
            # Check if already registered
            existing = await media_service.get_media_by_file_path(file_path)
            if existing:
                skipped_count += 1
                continue

            # Determine media type
            media_type = get_media_type(file_path)
            if media_type == "unknown":
                skipped_count += 1
                continue

            # Extract metadata
            metadata = extract_metadata(file_path)
            shot_at = metadata.shot_at if metadata else None

            # Generate thumbnail
            thumbnail_path = generate_thumbnail(file_path)

            # Create media
            media = await media_service.create_media(
                user_id=current_user.id,
                media_type=media_type,
                file_path=file_path,
                thumbnail_path=thumbnail_path,
                shot_at=shot_at,
            )
            created_ids.append(media.id)

        except Exception as e:
            errors.append(f"{file_path}: {str(e)}")

    return MediaBulkCreateResponse(
        created_count=len(created_ids),
        skipped_count=skipped_count,
        errors=errors[:100],  # Limit error messages
        created_ids=created_ids,
    )


@router.put("/{media_id}", response_model=MediaResponse)
async def update_media(
    media_id: UUID,
    data: MediaUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MediaResponse:
    """
    Update media attributes.

    Args:
        media_id: Media UUID.
        data: Update data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Updated media.
    """
    media_service = MediaService(db)

    media = await media_service.update_media(
        media_id=media_id,
        current_user_id=current_user.id,
        is_admin=current_user.is_admin,
        title=data.title,
        description=data.description,
        shot_at=data.shot_at,
    )

    return MediaResponse.model_validate(media)


@router.delete("/{media_id}", status_code=204)
async def delete_media(
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Delete a media.

    Args:
        media_id: Media UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    media_service = MediaService(db)

    await media_service.delete_media(
        media_id=media_id,
        current_user_id=current_user.id,
        is_admin=current_user.is_admin,
    )


@router.get("/{media_id}/thumbnail")
async def get_thumbnail(
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Get thumbnail path for media.

    Args:
        media_id: Media UUID.
        db: Database session.

    Returns:
        Thumbnail information.
    """
    media_service = MediaService(db)
    media = await media_service.get_media(media_id)

    if not media.thumbnail_path:
        # Try to generate thumbnail on demand
        if media.file_path:
            thumbnail_path = generate_thumbnail(media.file_path)
            if thumbnail_path:
                await media_service.update_media(
                    media_id=media_id,
                    current_user_id=media.user_id,
                    is_admin=True,  # System update
                )
                return {"thumbnail_path": thumbnail_path}

        raise NotFoundError("サムネイル", str(media_id))

    return {"thumbnail_path": media.thumbnail_path}


@router.get("/{media_id}/view")
async def view_media(
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
) -> dict:
    """
    Get media for viewing (increments view count).

    Args:
        media_id: Media UUID.
        db: Database session.
        current_user: Current authenticated user (optional).

    Returns:
        Media view information.
    """
    media_service = MediaService(db)
    media = await media_service.get_media(media_id)

    # Increment view count (if not the owner)
    if current_user and current_user.id != media.user_id:
        await media_service.increment_view_count(media_id)

    return {
        "id": media.id,
        "type": media.type,
        "file_path": media.file_path,
        "youtube_url": media.youtube_url,
        "youtube_video_id": media.youtube_video_id,
        "title": media.title,
        "view_count": media.view_count + 1 if current_user and current_user.id != media.user_id else media.view_count,
    }


@router.get("/{media_id}/share-url", response_model=ShareUrlResponse)
async def get_share_url(
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ShareUrlResponse:
    """
    Get shareable URL for media.

    Args:
        media_id: Media UUID.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Share URL information.
    """
    media_service = MediaService(db)
    media = await media_service.get_media(media_id)

    # Generate share URL (simple implementation - could use signed URLs)
    share_url = f"/media/{media_id}/shared"

    return ShareUrlResponse(
        media_id=media_id,
        share_url=share_url,
        expires_at=None,  # No expiration for now
    )


def _extract_youtube_video_id(url: str) -> Optional[str]:
    """
    Extract YouTube video ID from URL.

    Supports various YouTube URL formats:
    - https://www.youtube.com/watch?v=VIDEO_ID
    - https://youtu.be/VIDEO_ID
    - https://www.youtube.com/embed/VIDEO_ID

    Args:
        url: YouTube URL.

    Returns:
        Video ID or None if invalid.
    """
    import re

    patterns = [
        r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]{11})',
        r'youtube\.com/watch\?.*v=([a-zA-Z0-9_-]{11})',
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)

    return None
