"""
Industry Router.

業界・用途関連のAPIエンドポイント定義。
"""

from typing import Optional, Union
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.middleware.auth import get_current_user, get_current_user_optional
from app.models.user import User
from app.schemas.industry import (
    AssociationResponse,
    IndustryCreate,
    IndustryDetailResponse,
    IndustryListResponse,
    IndustryResponse,
    IndustryUpdate,
    MediaAssociationRequest,
    UsageCreate,
    UsageDetailResponse,
    UsageListResponse,
    UsageResponse,
    UsageUpdate,
)
from app.services.industry_service import IndustryService

templates = Jinja2Templates(directory="templates")

router = APIRouter(prefix="/api/industries", tags=["industries"])


# Industry endpoints
@router.get("", response_model=IndustryListResponse)
async def list_industries(
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="取得件数",
    ),
    search: Optional[str] = Query(None, description="業界名検索"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IndustryListResponse:
    """
    Get paginated list of industries.

    Args:
        skip: Number of records to skip.
        limit: Maximum number of records.
        search: Search by industry name.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Paginated industry list.
    """
    industry_service = IndustryService(db)

    items = await industry_service.get_industry_list(
        skip=skip,
        limit=limit,
        search=search,
    )
    total = await industry_service.get_industry_count()

    return IndustryListResponse(
        items=[IndustryResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{industry_id}", response_model=IndustryDetailResponse)
async def get_industry(
    industry_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IndustryDetailResponse:
    """
    Get industry detail by ID.

    Args:
        industry_id: Industry UUID.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Industry detail with usages.
    """
    industry_service = IndustryService(db)
    industry = await industry_service.get_industry(industry_id, include_usages=True)

    response = IndustryDetailResponse.model_validate(industry)
    response.usages = [
        UsageResponse.model_validate(u) for u in (industry.usages or [])
    ]
    response.usage_count = len(response.usages)
    return response


@router.post("", response_model=IndustryResponse, status_code=201)
async def create_industry(
    data: IndustryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IndustryResponse:
    """
    Create a new industry.

    Args:
        data: Industry creation data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Created industry.
    """
    industry_service = IndustryService(db)

    industry = await industry_service.create_industry(
        name=data.name,
        description=data.description,
    )
    await db.commit()

    return IndustryResponse.model_validate(industry)


@router.put("/{industry_id}", response_model=IndustryResponse)
async def update_industry(
    industry_id: UUID,
    data: IndustryUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IndustryResponse:
    """
    Update an industry.

    Args:
        industry_id: Industry UUID.
        data: Industry update data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Updated industry.
    """
    industry_service = IndustryService(db)

    industry = await industry_service.update_industry(
        industry_id=industry_id,
        name=data.name,
        description=data.description,
    )
    await db.commit()

    return IndustryResponse.model_validate(industry)


@router.delete("/{industry_id}", status_code=204)
async def delete_industry(
    industry_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Delete an industry.

    Args:
        industry_id: Industry UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    industry_service = IndustryService(db)
    await industry_service.delete_industry(industry_id)
    await db.commit()


# Usage endpoints under industry
@router.get("/{industry_id}/usages", response_model=UsageListResponse)
async def list_usages_by_industry(
    industry_id: UUID,
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="取得件数",
    ),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UsageListResponse:
    """
    Get usages for a specific industry.

    Args:
        industry_id: Industry UUID.
        skip: Number of records to skip.
        limit: Maximum number of records.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Paginated usage list.
    """
    industry_service = IndustryService(db)

    items = await industry_service.get_usages_by_industry(
        industry_id=industry_id,
        skip=skip,
        limit=limit,
    )
    total = await industry_service.get_usage_count(industry_id=industry_id)

    return UsageListResponse(
        items=[UsageResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post(
    "/{industry_id}/usages",
    response_model=UsageResponse,
    status_code=201,
)
async def create_usage(
    industry_id: UUID,
    data: UsageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UsageResponse:
    """
    Create a new usage under an industry.

    Args:
        industry_id: Industry UUID.
        data: Usage creation data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Created usage.
    """
    industry_service = IndustryService(db)

    usage = await industry_service.create_usage(
        industry_id=industry_id,
        name=data.name,
        description=data.description,
    )
    await db.commit()

    return UsageResponse.model_validate(usage)


# Standalone usage endpoints
usages_router = APIRouter(prefix="/api/usages", tags=["usages"])


@usages_router.get("", response_model=None)
async def list_all_usages(
    request: Request,
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="取得件数",
    ),
    search: Optional[str] = Query(None, description="用途名検索"),
    industry_id: Optional[UUID] = Query(None, description="業界IDフィルタ"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
    hx_request: Optional[str] = Header(None, alias="HX-Request"),
) -> Union[UsageListResponse, HTMLResponse]:
    """
    Get all usages across all industries.

    Args:
        request: FastAPI request.
        skip: Number of records to skip.
        limit: Maximum number of records.
        search: Search by usage name.
        industry_id: Filter by industry ID.
        db: Database session.
        current_user: Current authenticated user.
        hx_request: HTMX request header.

    Returns:
        Paginated usage list (JSON or HTML).
    """
    industry_service = IndustryService(db)

    items = await industry_service.get_all_usages(
        skip=skip,
        limit=limit,
        search=search,
        industry_id=industry_id,
    )
    total = await industry_service.get_usage_count(industry_id=industry_id)

    # HTMX request: return HTML partial
    if hx_request:
        return templates.TemplateResponse(
            "partials/usage_list.html",
            {
                "request": request,
                "items": items,
                "total": total,
                "skip": skip,
                "limit": limit,
            },
        )

    # Regular request: return JSON
    return UsageListResponse(
        items=[UsageResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@usages_router.get("/{usage_id}", response_model=UsageDetailResponse)
async def get_usage(
    usage_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UsageDetailResponse:
    """
    Get usage detail by ID.

    Args:
        usage_id: Usage UUID.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Usage detail.
    """
    industry_service = IndustryService(db)
    usage = await industry_service.get_usage(
        usage_id,
        include_industry=True,
        include_medias=True,
    )

    response = UsageDetailResponse.model_validate(usage)
    response.industry_name = usage.industry.name if usage.industry else None
    response.media_count = len(usage.medias) if usage.medias else 0
    return response


@usages_router.put("/{usage_id}", response_model=UsageResponse)
async def update_usage(
    usage_id: UUID,
    data: UsageUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UsageResponse:
    """
    Update a usage.

    Args:
        usage_id: Usage UUID.
        data: Usage update data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Updated usage.
    """
    industry_service = IndustryService(db)

    usage = await industry_service.update_usage(
        usage_id=usage_id,
        name=data.name,
        description=data.description,
        industry_id=data.industry_id,
    )
    await db.commit()

    return UsageResponse.model_validate(usage)


@usages_router.delete("/{usage_id}", status_code=204)
async def delete_usage(
    usage_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Delete a usage.

    Args:
        usage_id: Usage UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    industry_service = IndustryService(db)
    await industry_service.delete_usage(usage_id)
    await db.commit()


@usages_router.post(
    "/{usage_id}/medias",
    response_model=AssociationResponse,
    status_code=201,
)
async def add_media_to_usage(
    usage_id: UUID,
    data: MediaAssociationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AssociationResponse:
    """
    Associate a media with a usage.

    Args:
        usage_id: Usage UUID.
        data: Media association data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Association result.
    """
    industry_service = IndustryService(db)

    await industry_service.add_media_to_usage(usage_id, data.media_id)
    await db.commit()

    return AssociationResponse(
        success=True,
        message="メディアを用途に紐づけました",
    )


@usages_router.delete("/{usage_id}/medias/{media_id}", status_code=204)
async def remove_media_from_usage(
    usage_id: UUID,
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Remove media association from a usage.

    Args:
        usage_id: Usage UUID.
        media_id: Media UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    industry_service = IndustryService(db)
    await industry_service.remove_media_from_usage(usage_id, media_id)
    await db.commit()
