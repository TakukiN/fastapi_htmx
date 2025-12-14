"""
Search Router.

検索関連のAPIエンドポイント定義。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.schemas.media import MediaDetailResponse, MediaListResponse, MediaResponse
from app.services.search_service import SearchService

router = APIRouter(prefix="/api/search", tags=["search"])


@router.get("", response_model=MediaListResponse)
async def search_media(
    q: Optional[str] = Query(None, description="検索キーワード"),
    tag_ids: Optional[str] = Query(None, description="タグID（カンマ区切り）"),
    tag_names: Optional[str] = Query(None, description="タグ名（カンマ区切り）"),
    media_type: Optional[str] = Query(None, description="メディア種別 (image/video/youtube)"),
    user_id: Optional[UUID] = Query(None, description="ユーザーID"),
    shot_at_from: Optional[datetime] = Query(None, description="撮影日（開始）"),
    shot_at_to: Optional[datetime] = Query(None, description="撮影日（終了）"),
    created_at_from: Optional[datetime] = Query(None, description="投稿日（開始）"),
    created_at_to: Optional[datetime] = Query(None, description="投稿日（終了）"),
    order_by: str = Query("created_at", description="ソートキー"),
    order_desc: bool = Query(True, description="降順ソート"),
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> MediaListResponse:
    """
    Search media with various filters.

    Supports:
    - Keyword search (title/description)
    - Tag filtering (by ID or name)
    - Media type filtering
    - User filtering
    - Date range filtering (shot date or created date)
    - Sorting and pagination

    Args:
        q: Search keyword.
        tag_ids: Comma-separated tag UUIDs.
        tag_names: Comma-separated tag names.
        media_type: Media type filter.
        user_id: User ID filter.
        shot_at_from: Shot date range start.
        shot_at_to: Shot date range end.
        created_at_from: Created date range start.
        created_at_to: Created date range end.
        order_by: Sort field.
        order_desc: Sort descending.
        skip: Records to skip.
        limit: Maximum records.
        db: Database session.

    Returns:
        Paginated search results.
    """
    search_service = SearchService(db)

    # Parse tag IDs
    parsed_tag_ids = None
    if tag_ids:
        try:
            parsed_tag_ids = [UUID(tid.strip()) for tid in tag_ids.split(",") if tid.strip()]
        except ValueError:
            parsed_tag_ids = None

    # Parse tag names
    parsed_tag_names = None
    if tag_names:
        parsed_tag_names = [name.strip() for name in tag_names.split(",") if name.strip()]

    items, total = await search_service.search_media(
        keyword=q,
        tag_ids=parsed_tag_ids,
        tag_names=parsed_tag_names,
        media_type=media_type,
        user_id=user_id,
        shot_at_from=shot_at_from,
        shot_at_to=shot_at_to,
        created_at_from=created_at_from,
        created_at_to=created_at_to,
        order_by=order_by,
        order_desc=order_desc,
        skip=skip,
        limit=limit,
    )

    return MediaListResponse(
        items=[MediaResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/fulltext", response_model=MediaListResponse)
async def fulltext_search(
    q: str = Query(..., min_length=1, description="検索クエリ"),
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> MediaListResponse:
    """
    Full-text search across title, description, and tags.

    Args:
        q: Search query.
        skip: Records to skip.
        limit: Maximum records.
        db: Database session.

    Returns:
        Paginated search results.
    """
    search_service = SearchService(db)

    items, total = await search_service.fulltext_search(
        query=q,
        skip=skip,
        limit=limit,
    )

    return MediaListResponse(
        items=[MediaResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/recent", response_model=list[MediaResponse])
async def get_recent_media(
    limit: int = Query(20, ge=1, le=100, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> list[MediaResponse]:
    """
    Get recently added media.

    Args:
        limit: Maximum records.
        db: Database session.

    Returns:
        List of recent media.
    """
    search_service = SearchService(db)
    items = await search_service.get_recent_media(limit=limit)
    return [MediaResponse.model_validate(item) for item in items]


@router.get("/popular", response_model=list[MediaResponse])
async def get_popular_media(
    limit: int = Query(20, ge=1, le=100, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> list[MediaResponse]:
    """
    Get popular media by view count.

    Args:
        limit: Maximum records.
        db: Database session.

    Returns:
        List of popular media.
    """
    search_service = SearchService(db)
    items = await search_service.get_popular_media(limit=limit)
    return [MediaResponse.model_validate(item) for item in items]


@router.get("/by-type/{media_type}", response_model=MediaListResponse)
async def search_by_type(
    media_type: str,
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> MediaListResponse:
    """
    Search media by type.

    Args:
        media_type: Media type (image/video/youtube).
        skip: Records to skip.
        limit: Maximum records.
        db: Database session.

    Returns:
        Paginated search results.
    """
    search_service = SearchService(db)

    items, total = await search_service.search_by_type(
        media_type=media_type,
        skip=skip,
        limit=limit,
    )

    return MediaListResponse(
        items=[MediaResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/by-date", response_model=MediaListResponse)
async def search_by_date(
    from_date: Optional[datetime] = Query(None, description="開始日"),
    to_date: Optional[datetime] = Query(None, description="終了日"),
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE, description="取得件数"),
    db: AsyncSession = Depends(get_db),
) -> MediaListResponse:
    """
    Search media by shot date range.

    Args:
        from_date: Start date.
        to_date: End date.
        skip: Records to skip.
        limit: Maximum records.
        db: Database session.

    Returns:
        Paginated search results.
    """
    search_service = SearchService(db)

    items, total = await search_service.search_by_date_range(
        shot_at_from=from_date,
        shot_at_to=to_date,
        skip=skip,
        limit=limit,
    )

    return MediaListResponse(
        items=[MediaResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )
