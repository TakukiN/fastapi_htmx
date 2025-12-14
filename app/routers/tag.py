"""
Tag Router.

タグ関連のAPIエンドポイント定義。
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.tag import (
    MediaTagsRequest,
    MediaTagsResponse,
    TagCreate,
    TagListResponse,
    TagResponse,
    TagSuggestResponse,
    TagUpdate,
)
from app.services.media_service import MediaService
from app.services.tag_service import TagService

router = APIRouter(prefix="/api/tags", tags=["tags"])


@router.get("", response_model=TagListResponse)
async def list_tags(
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(100, ge=1, le=500, description="取得件数"),
    include_auto: bool = Query(True, description="自動生成タグを含む"),
    db: AsyncSession = Depends(get_db),
) -> TagListResponse:
    """
    Get paginated list of tags.

    Args:
        skip: Number of records to skip.
        limit: Maximum number of records.
        include_auto: Include auto-generated tags.
        db: Database session.

    Returns:
        Paginated tag list.
    """
    tag_service = TagService(db)

    items = await tag_service.get_tag_list(
        skip=skip,
        limit=limit,
        include_auto=include_auto,
    )
    total = await tag_service.get_tag_count(include_auto=include_auto)

    return TagListResponse(
        items=[TagResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/suggest", response_model=TagSuggestResponse)
async def suggest_tags(
    q: str = Query("", description="検索クエリ"),
    limit: int = Query(10, ge=1, le=50, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> TagSuggestResponse:
    """
    Suggest tags for autocomplete.

    Args:
        q: Search query (prefix match).
        limit: Maximum suggestions.
        db: Database session.

    Returns:
        Tag suggestions.
    """
    tag_service = TagService(db)
    tags = await tag_service.suggest_tags(query=q, limit=limit)

    return TagSuggestResponse(
        suggestions=[TagResponse.model_validate(tag) for tag in tags]
    )


@router.get("/popular", response_model=list[TagResponse])
async def get_popular_tags(
    limit: int = Query(20, ge=1, le=100, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> list[TagResponse]:
    """
    Get most popular tags by usage.

    Args:
        limit: Maximum number of tags.
        db: Database session.

    Returns:
        List of popular tags.
    """
    tag_service = TagService(db)
    tags = await tag_service.get_popular_tags(limit=limit)
    return [TagResponse.model_validate(tag) for tag in tags]


@router.get("/{tag_id}", response_model=TagResponse)
async def get_tag(
    tag_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> TagResponse:
    """
    Get tag by ID.

    Args:
        tag_id: Tag UUID.
        db: Database session.

    Returns:
        Tag details.
    """
    tag_service = TagService(db)
    tag = await tag_service.get_tag(tag_id)
    return TagResponse.model_validate(tag)


@router.post("", response_model=TagResponse, status_code=201)
async def create_tag(
    data: TagCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TagResponse:
    """
    Create a new tag.

    Args:
        data: Tag creation data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Created tag.
    """
    tag_service = TagService(db)
    tag = await tag_service.create_tag(
        name=data.name,
        glossary_id=data.glossary_id,
    )
    return TagResponse.model_validate(tag)


@router.put("/{tag_id}", response_model=TagResponse)
async def update_tag(
    tag_id: UUID,
    data: TagUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TagResponse:
    """
    Update tag.

    Args:
        tag_id: Tag UUID.
        data: Update data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Updated tag.
    """
    tag_service = TagService(db)
    tag = await tag_service.update_tag(
        tag_id=tag_id,
        name=data.name,
        glossary_id=data.glossary_id,
    )
    return TagResponse.model_validate(tag)


@router.delete("/{tag_id}", status_code=204)
async def delete_tag(
    tag_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Delete a tag.

    Args:
        tag_id: Tag UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    tag_service = TagService(db)
    await tag_service.delete_tag(tag_id)


# Media-Tag association endpoints
media_tag_router = APIRouter(prefix="/api/medias", tags=["media-tags"])


@media_tag_router.get("/{media_id}/tags", response_model=list[TagResponse])
async def get_media_tags(
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> list[TagResponse]:
    """
    Get all tags for a media.

    Args:
        media_id: Media UUID.
        db: Database session.

    Returns:
        List of tags.
    """
    # Verify media exists
    media_service = MediaService(db)
    await media_service.get_media(media_id)

    tag_service = TagService(db)
    tags = await tag_service.get_media_tags(media_id)
    return [TagResponse.model_validate(tag) for tag in tags]


@media_tag_router.post("/{media_id}/tags", response_model=MediaTagsResponse)
async def add_tags_to_media(
    media_id: UUID,
    data: MediaTagsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MediaTagsResponse:
    """
    Add tags to media.

    Args:
        media_id: Media UUID.
        data: Tag IDs and/or names to add.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Updated media tags.
    """
    # Verify media exists
    media_service = MediaService(db)
    await media_service.get_media(media_id)

    tag_service = TagService(db)
    added_count = 0

    # Add by tag IDs
    for tag_id in data.tag_ids:
        if await tag_service.add_tag_to_media(media_id, tag_id):
            added_count += 1

    # Add by tag names (creates if not exists)
    if data.tag_names:
        added_tags = await tag_service.add_tags_to_media(
            media_id=media_id,
            tag_names=data.tag_names,
        )
        added_count += len(added_tags)

    # Get updated tags
    tags = await tag_service.get_media_tags(media_id)

    return MediaTagsResponse(
        media_id=media_id,
        tags=[TagResponse.model_validate(tag) for tag in tags],
        added_count=added_count,
    )


@media_tag_router.delete("/{media_id}/tags/{tag_id}", status_code=204)
async def remove_tag_from_media(
    media_id: UUID,
    tag_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Remove tag from media.

    Args:
        media_id: Media UUID.
        tag_id: Tag UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    # Verify media exists
    media_service = MediaService(db)
    await media_service.get_media(media_id)

    tag_service = TagService(db)
    await tag_service.remove_tag_from_media(media_id, tag_id)
