"""
Report Router.

レポート関連のAPIエンドポイント定義。
"""

from datetime import date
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
from app.schemas.report import (
    AssociationResponse,
    CompanyAssociationRequest,
    CompanyBriefResponse,
    MediaAssociationRequest,
    MediaBriefResponse,
    ReportCreate,
    ReportDetailResponse,
    ReportListResponse,
    ReportResponse,
    ReportUpdate,
    UserBriefResponse,
    VisitorRequest,
    VisitorResponse,
)
from app.services.report_service import ReportService

templates = Jinja2Templates(directory="templates")

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("", response_model=None)
async def list_reports(
    request: Request,
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="取得件数",
    ),
    user_id: Optional[UUID] = Query(None, description="作成者IDフィルタ"),
    company_id: Optional[UUID] = Query(None, description="関連会社IDフィルタ"),
    start_date: Optional[date] = Query(None, alias="date_from", description="出張日開始"),
    end_date: Optional[date] = Query(None, alias="date_to", description="出張日終了"),
    search: Optional[str] = Query(None, description="タイトル検索"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
    hx_request: Optional[str] = Header(None, alias="HX-Request"),
) -> Union[ReportListResponse, HTMLResponse]:
    """
    Get paginated list of reports.

    Args:
        request: FastAPI request.
        skip: Number of records to skip.
        limit: Maximum number of records.
        user_id: Filter by author user ID.
        company_id: Filter by associated company ID.
        start_date: Filter by visit date (from).
        end_date: Filter by visit date (to).
        search: Search by title.
        db: Database session.
        current_user: Current authenticated user.
        hx_request: HTMX request header.

    Returns:
        Paginated report list (JSON or HTML).
    """
    report_service = ReportService(db)

    items = await report_service.get_report_list(
        skip=skip,
        limit=limit,
        user_id=user_id,
        company_id=company_id,
        start_date=start_date,
        end_date=end_date,
        search=search,
    )
    total = await report_service.get_report_count(
        user_id=user_id,
        company_id=company_id,
        start_date=start_date,
        end_date=end_date,
    )

    # HTMX request: return HTML partial
    if hx_request:
        return templates.TemplateResponse(
            "partials/report_list.html",
            {
                "request": request,
                "items": items,
                "total": total,
                "skip": skip,
                "limit": limit,
            },
        )

    # Regular request: return JSON
    return ReportListResponse(
        items=[ReportResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/me", response_model=ReportListResponse)
async def list_my_reports(
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="取得件数",
    ),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportListResponse:
    """
    Get current user's reports.

    Args:
        skip: Number of records to skip.
        limit: Maximum number of records.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Paginated report list.
    """
    report_service = ReportService(db)

    items = await report_service.get_report_list(
        skip=skip,
        limit=limit,
        user_id=current_user.id,
    )
    total = await report_service.get_report_count(user_id=current_user.id)

    return ReportListResponse(
        items=[ReportResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{report_id}", response_model=ReportDetailResponse)
async def get_report(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportDetailResponse:
    """
    Get report detail by ID.

    Args:
        report_id: Report UUID.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Report detail with relations.
    """
    report_service = ReportService(db)
    report = await report_service.get_report_with_relations(report_id)

    response = ReportDetailResponse.model_validate(report)

    # Set user info
    if report.user:
        response.user = UserBriefResponse.model_validate(report.user)

    # Set visitors
    response.visitors = []
    if report.visitors:
        for visitor in report.visitors:
            visitor_resp = VisitorResponse(
                id=visitor.id,
                user_id=visitor.user_id,
                username=visitor.user.username if visitor.user else None,
                display_name=visitor.user.display_name if visitor.user else None,
            )
            response.visitors.append(visitor_resp)

    # Set companies
    response.companies = [
        CompanyBriefResponse.model_validate(c) for c in (report.companies or [])
    ]

    # Set medias
    response.medias = [
        MediaBriefResponse.model_validate(m) for m in (report.medias or [])
    ]

    # Set counts
    response.visitor_count = len(response.visitors)
    response.company_count = len(response.companies)
    response.media_count = len(response.medias)

    return response


@router.post("", response_model=ReportResponse, status_code=201)
async def create_report(
    data: ReportCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportResponse:
    """
    Create a new report.

    Args:
        data: Report creation data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Created report.
    """
    report_service = ReportService(db)

    report = await report_service.create_report(
        user_id=current_user.id,
        title=data.title,
        visit_date=data.visit_date,
        content=data.content,
        visitor_ids=data.visitor_ids,
        company_ids=data.company_ids,
    )
    await db.commit()

    return ReportResponse.model_validate(report)


@router.put("/{report_id}", response_model=ReportResponse)
async def update_report(
    report_id: UUID,
    data: ReportUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportResponse:
    """
    Update a report.

    Args:
        report_id: Report UUID.
        data: Report update data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Updated report.
    """
    report_service = ReportService(db)

    report = await report_service.update_report(
        report_id=report_id,
        current_user_id=current_user.id,
        is_admin=current_user.role == "admin",
        title=data.title,
        visit_date=data.visit_date,
        content=data.content,
    )
    await db.commit()

    return ReportResponse.model_validate(report)


@router.delete("/{report_id}", status_code=204)
async def delete_report(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Delete a report.

    Args:
        report_id: Report UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    report_service = ReportService(db)
    await report_service.delete_report(
        report_id=report_id,
        current_user_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    await db.commit()


# Visitor endpoints
@router.get("/{report_id}/visitors", response_model=list[VisitorResponse])
async def list_visitors(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[VisitorResponse]:
    """
    Get all visitors for a report.

    Args:
        report_id: Report UUID.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        List of visitors.
    """
    report_service = ReportService(db)
    visitors = await report_service.get_visitors(report_id)

    return [
        VisitorResponse(
            id=v.id,
            user_id=v.user_id,
            username=v.user.username if v.user else None,
            display_name=v.user.display_name if v.user else None,
        )
        for v in visitors
    ]


@router.post(
    "/{report_id}/visitors",
    response_model=AssociationResponse,
    status_code=201,
)
async def add_visitor(
    report_id: UUID,
    data: VisitorRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AssociationResponse:
    """
    Add a visitor to a report.

    Args:
        report_id: Report UUID.
        data: Visitor data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Association result.
    """
    report_service = ReportService(db)

    await report_service.add_visitor(
        report_id=report_id,
        user_id=data.user_id,
        current_user_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    await db.commit()

    return AssociationResponse(
        success=True,
        message="同行者を追加しました",
    )


@router.delete("/{report_id}/visitors/{user_id}", status_code=204)
async def remove_visitor(
    report_id: UUID,
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Remove a visitor from a report.

    Args:
        report_id: Report UUID.
        user_id: Visitor user ID.
        db: Database session.
        current_user: Current authenticated user.
    """
    report_service = ReportService(db)
    await report_service.remove_visitor(
        report_id=report_id,
        user_id=user_id,
        current_user_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    await db.commit()


# Media association endpoints
@router.post(
    "/{report_id}/medias",
    response_model=AssociationResponse,
    status_code=201,
)
async def add_media_to_report(
    report_id: UUID,
    data: MediaAssociationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AssociationResponse:
    """
    Associate a media with a report.

    Args:
        report_id: Report UUID.
        data: Media association data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Association result.
    """
    report_service = ReportService(db)

    await report_service.add_media(
        report_id=report_id,
        media_id=data.media_id,
        current_user_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    await db.commit()

    return AssociationResponse(
        success=True,
        message="メディアをレポートに紐づけました",
    )


@router.delete("/{report_id}/medias/{media_id}", status_code=204)
async def remove_media_from_report(
    report_id: UUID,
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Remove media association from a report.

    Args:
        report_id: Report UUID.
        media_id: Media UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    report_service = ReportService(db)
    await report_service.remove_media(
        report_id=report_id,
        media_id=media_id,
        current_user_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    await db.commit()


# Company association endpoints
@router.post(
    "/{report_id}/companies",
    response_model=AssociationResponse,
    status_code=201,
)
async def add_company_to_report(
    report_id: UUID,
    data: CompanyAssociationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AssociationResponse:
    """
    Associate a company with a report.

    Args:
        report_id: Report UUID.
        data: Company association data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Association result.
    """
    report_service = ReportService(db)

    await report_service.add_company(
        report_id=report_id,
        company_id=data.company_id,
        current_user_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    await db.commit()

    return AssociationResponse(
        success=True,
        message="会社をレポートに紐づけました",
    )


@router.delete("/{report_id}/companies/{company_id}", status_code=204)
async def remove_company_from_report(
    report_id: UUID,
    company_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Remove company association from a report.

    Args:
        report_id: Report UUID.
        company_id: Company UUID.
        db: Database session.
        current_user: Current authenticated user.
    """
    report_service = ReportService(db)
    await report_service.remove_company(
        report_id=report_id,
        company_id=company_id,
        current_user_id=current_user.id,
        is_admin=current_user.role == "admin",
    )
    await db.commit()
