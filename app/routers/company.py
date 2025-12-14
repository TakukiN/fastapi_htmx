"""
Company Router.

会社関連のAPIエンドポイント定義。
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
from app.schemas.company import (
    CompanyCreate,
    CompanyDetailResponse,
    CompanyListResponse,
    CompanyLocationCreate,
    CompanyLocationResponse,
    CompanyLocationUpdate,
    CompanyResponse,
    CompanyUpdate,
    MediaAssociationRequest,
    MediaAssociationResponse,
)
from app.services.company_service import CompanyService

router = APIRouter(prefix="/api/companies", tags=["companies"])
templates = Jinja2Templates(directory="templates")


@router.get("", response_model=CompanyListResponse)
async def list_companies(
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="取得件数",
    ),
    company_type: Optional[str] = Query(None, description="会社種別フィルタ"),
    search: Optional[str] = Query(None, description="会社名検索"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CompanyListResponse:
    """
    Get paginated list of companies.

    Args:
        skip: Number of records to skip.
        limit: Maximum number of records.
        company_type: Filter by company type (competitor/customer/own).
        search: Search by company name.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Paginated company list.
    """
    company_service = CompanyService(db)

    items = await company_service.get_company_list(
        skip=skip,
        limit=limit,
        company_type=company_type,
        search=search,
    )
    total = await company_service.get_company_count(company_type=company_type)

    return CompanyListResponse(
        items=[CompanyResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/competitors", response_model=None)
async def list_competitors(
    request: Request,
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="取得件数",
    ),
    search: Optional[str] = Query(None, description="会社名検索"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
    hx_request: Optional[str] = Header(None, alias="HX-Request"),
) -> Union[CompanyListResponse, HTMLResponse]:
    """
    Get list of competitor companies.

    Args:
        request: FastAPI request.
        skip: Number of records to skip.
        limit: Maximum number of records.
        search: Search by company name.
        db: Database session.
        current_user: Current authenticated user.
        hx_request: HTMX request header.

    Returns:
        Paginated competitor list (JSON or HTML).
    """
    company_service = CompanyService(db)

    items = await company_service.get_competitors(skip=skip, limit=limit, search=search)
    total = await company_service.get_company_count(company_type="competitor", search=search)

    # HTMX request: return HTML partial
    if hx_request:
        return templates.TemplateResponse(
            "partials/company_list.html",
            {
                "request": request,
                "items": items,
                "total": total,
                "skip": skip,
                "limit": limit,
                "company_type": "competitor",
                "list_id": "competitor-list",
                "endpoint": "competitors",
            },
        )

    # Regular request: return JSON
    return CompanyListResponse(
        items=[CompanyResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/customers", response_model=None)
async def list_customers(
    request: Request,
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="取得件数",
    ),
    search: Optional[str] = Query(None, description="会社名検索"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
    hx_request: Optional[str] = Header(None, alias="HX-Request"),
) -> Union[CompanyListResponse, HTMLResponse]:
    """
    Get list of customer companies.

    Args:
        request: FastAPI request.
        skip: Number of records to skip.
        limit: Maximum number of records.
        search: Search by company name.
        db: Database session.
        current_user: Current authenticated user.
        hx_request: HTMX request header.

    Returns:
        Paginated customer list (JSON or HTML).
    """
    company_service = CompanyService(db)

    items = await company_service.get_customers(skip=skip, limit=limit, search=search)
    total = await company_service.get_company_count(company_type="customer", search=search)

    # HTMX request: return HTML partial
    if hx_request:
        return templates.TemplateResponse(
            "partials/company_list.html",
            {
                "request": request,
                "items": items,
                "total": total,
                "skip": skip,
                "limit": limit,
                "company_type": "customer",
                "list_id": "customer-list",
                "endpoint": "customers",
            },
        )

    # Regular request: return JSON
    return CompanyListResponse(
        items=[CompanyResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/own", response_model=CompanyDetailResponse)
async def get_own_company(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CompanyDetailResponse:
    """
    Get own company information.

    Args:
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Own company detail.
    """
    company_service = CompanyService(db)
    company = await company_service.get_own_company()

    response = CompanyDetailResponse.model_validate(company)
    response.location_count = len(company.locations) if company.locations else 0
    response.media_count = len(company.medias) if company.medias else 0
    return response


@router.get("/{company_id}", response_model=CompanyDetailResponse)
async def get_company(
    company_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CompanyDetailResponse:
    """
    Get company detail by ID.

    Args:
        company_id: Company UUID.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Company detail with locations.
    """
    company_service = CompanyService(db)
    company = await company_service.get_company(
        company_id,
        include_locations=True,
        include_medias=True,
    )

    response = CompanyDetailResponse.model_validate(company)
    response.location_count = len(company.locations) if company.locations else 0
    response.media_count = len(company.medias) if company.medias else 0
    return response


@router.post("", response_model=CompanyResponse, status_code=201)
async def create_company(
    data: CompanyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CompanyResponse:
    """
    Create a new company.

    Args:
        data: Company creation data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Created company.
    """
    company_service = CompanyService(db)

    company = await company_service.create_company(
        name=data.name,
        company_type=data.type,
        url=data.url,
        description=data.description,
    )
    await db.commit()

    return CompanyResponse.model_validate(company)


@router.put("/{company_id}", response_model=CompanyResponse)
async def update_company(
    company_id: UUID,
    data: CompanyUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CompanyResponse:
    """
    Update a company.

    Args:
        company_id: Company UUID.
        data: Company update data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Updated company.
    """
    company_service = CompanyService(db)

    company = await company_service.update_company(
        company_id=company_id,
        name=data.name,
        company_type=data.type,
        url=data.url,
        description=data.description,
    )
    await db.commit()

    return CompanyResponse.model_validate(company)


@router.delete("/{company_id}", status_code=204)
async def delete_company(
    company_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Delete a company.

    Args:
        company_id: Company UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    company_service = CompanyService(db)
    await company_service.delete_company(company_id)
    await db.commit()


# Location endpoints
@router.get("/{company_id}/locations", response_model=list[CompanyLocationResponse])
async def list_locations(
    company_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[CompanyLocationResponse]:
    """
    Get all locations for a company.

    Args:
        company_id: Company UUID.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        List of company locations.
    """
    company_service = CompanyService(db)
    locations = await company_service.get_locations(company_id)
    return [CompanyLocationResponse.model_validate(loc) for loc in locations]


@router.post(
    "/{company_id}/locations",
    response_model=CompanyLocationResponse,
    status_code=201,
)
async def add_location(
    company_id: UUID,
    data: CompanyLocationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CompanyLocationResponse:
    """
    Add a location to a company.

    Args:
        company_id: Company UUID.
        data: Location creation data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Created location.
    """
    company_service = CompanyService(db)

    location = await company_service.add_location(
        company_id=company_id,
        address=data.address,
        google_map_url=data.google_map_url,
        latitude=data.latitude,
        longitude=data.longitude,
        is_primary=data.is_primary,
    )
    await db.commit()

    return CompanyLocationResponse.model_validate(location)


@router.put(
    "/{company_id}/locations/{location_id}",
    response_model=CompanyLocationResponse,
)
async def update_location(
    company_id: UUID,
    location_id: UUID,
    data: CompanyLocationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CompanyLocationResponse:
    """
    Update a company location.

    Args:
        company_id: Company UUID.
        location_id: Location UUID.
        data: Location update data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Updated location.
    """
    company_service = CompanyService(db)

    # Verify company exists
    await company_service.get_company(company_id)

    location = await company_service.update_location(
        location_id=location_id,
        address=data.address,
        google_map_url=data.google_map_url,
        latitude=data.latitude,
        longitude=data.longitude,
        is_primary=data.is_primary,
    )
    await db.commit()

    return CompanyLocationResponse.model_validate(location)


@router.delete("/{company_id}/locations/{location_id}", status_code=204)
async def delete_location(
    company_id: UUID,
    location_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Delete a company location.

    Args:
        company_id: Company UUID.
        location_id: Location UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    company_service = CompanyService(db)

    # Verify company exists
    await company_service.get_company(company_id)

    await company_service.delete_location(location_id)
    await db.commit()


# Media association endpoints
@router.post(
    "/{company_id}/medias",
    response_model=MediaAssociationResponse,
    status_code=201,
)
async def add_media_to_company(
    company_id: UUID,
    data: MediaAssociationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MediaAssociationResponse:
    """
    Associate a media with a company.

    Args:
        company_id: Company UUID.
        data: Media association data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Association result.
    """
    company_service = CompanyService(db)

    await company_service.add_media(company_id, data.media_id)
    await db.commit()

    return MediaAssociationResponse(
        success=True,
        message="メディアを会社に紐づけました",
    )


@router.delete("/{company_id}/medias/{media_id}", status_code=204)
async def remove_media_from_company(
    company_id: UUID,
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Remove media association from a company.

    Args:
        company_id: Company UUID.
        media_id: Media UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    company_service = CompanyService(db)
    await company_service.remove_media(company_id, media_id)
    await db.commit()
