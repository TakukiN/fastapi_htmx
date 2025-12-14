"""
Pages Router.

HTMLページを提供するルーター（担当B: メディア・検索画面）。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.exceptions import NotFoundError
from app.middleware.auth import get_current_user_optional
from app.models.user import User
from app.services.media_service import MediaService
from app.services.search_service import SearchService
from app.services.social_service import SocialService
from app.services.tag_service import TagService
from app.services.company_service import CompanyService
from app.services.report_service import ReportService
from app.services.industry_service import IndustryService
from app.services.user_service import UserService
from app.services.glossary_service import GlossaryService

router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
async def home_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render home page.
    """
    return templates.TemplateResponse(
        "pages/home.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


# ============================================================
# Auth Pages
# ============================================================


@router.get("/auth/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """
    Render login page.
    """
    return templates.TemplateResponse(
        "auth/login.html",
        {
            "request": request,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/auth/register", response_class=HTMLResponse)
async def register_page(request: Request):
    """
    Render registration page.
    """
    return templates.TemplateResponse(
        "auth/register.html",
        {
            "request": request,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/auth/profile", response_class=HTMLResponse)
async def profile_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render profile edit page.
    """
    return templates.TemplateResponse(
        "auth/profile_edit.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/auth/password", response_class=HTMLResponse)
async def password_change_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render password change page.
    """
    return templates.TemplateResponse(
        "auth/password_change.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/media", response_class=HTMLResponse)
async def media_list_page(
    request: Request,
    media_type: Optional[str] = Query(None),
    order_by: str = Query("created_at"),
    order_desc: bool = Query(True),
    skip: int = Query(0, ge=0),
    limit: int = Query(settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render media list page.
    """
    search_service = SearchService(db)

    items, total = await search_service.search_media(
        media_type=media_type,
        order_by=order_by,
        order_desc=order_desc,
        skip=skip,
        limit=limit,
    )

    return templates.TemplateResponse(
        "media/list.html",
        {
            "request": request,
            "items": items,
            "total": total,
            "skip": skip,
            "limit": limit,
            "load_more_url": "/media",
            "show_actions": current_user is not None,
            "current_user_id": current_user.id if current_user else None,
            "current_user": current_user,
            "filters": {
                "media_type": media_type,
                "order_by": order_by,
                "order_desc": order_desc,
            },
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/media/upload", response_class=HTMLResponse)
async def media_upload_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render media upload/registration page.
    """
    return templates.TemplateResponse(
        "media/upload.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/media/{media_id}", response_class=HTMLResponse)
async def media_detail_page(
    request: Request,
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render media detail page.
    """
    media_service = MediaService(db)
    social_service = SocialService(db)

    media = await media_service.get_media(media_id)
    if not media:
        raise NotFoundError("メディア", str(media_id))

    # Get comment count
    comment_count = 0  # Will be loaded via HTMX

    return templates.TemplateResponse(
        "media/detail.html",
        {
            "request": request,
            "media": media,
            "comment_count": comment_count,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/media/{media_id}/edit", response_class=HTMLResponse)
async def media_edit_page(
    request: Request,
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render media edit page.
    """
    media_service = MediaService(db)

    media = await media_service.get_media(media_id)
    if not media:
        raise NotFoundError("メディア", str(media_id))

    # Check permissions
    if not current_user:
        raise NotFoundError("メディア", str(media_id))

    if current_user.id != media.user_id and not getattr(current_user, "is_admin", False):
        raise NotFoundError("メディア", str(media_id))

    return templates.TemplateResponse(
        "media/edit.html",
        {
            "request": request,
            "media": media,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/youtube/register", response_class=HTMLResponse)
async def youtube_register_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render YouTube video registration page.
    """
    return templates.TemplateResponse(
        "youtube/register.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/media/{media_id}/ai-tag", response_class=HTMLResponse)
async def ai_tag_page(
    request: Request,
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render AI tag confirmation page.
    """
    media_service = MediaService(db)

    media = await media_service.get_media(media_id, include_tags=True)
    if not media:
        raise NotFoundError("メディア", str(media_id))

    return templates.TemplateResponse(
        "media/ai_tag_confirm.html",
        {
            "request": request,
            "media": media,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/search", response_class=HTMLResponse)
async def search_page(
    request: Request,
    q: Optional[str] = Query(None),
    tag_ids: Optional[str] = Query(None),
    tag_names: Optional[str] = Query(None),
    media_type: Optional[str] = Query(None),
    user_id: Optional[UUID] = Query(None),
    shot_at_from: Optional[datetime] = Query(None),
    shot_at_to: Optional[datetime] = Query(None),
    created_at_from: Optional[datetime] = Query(None),
    created_at_to: Optional[datetime] = Query(None),
    order_by: str = Query("created_at"),
    order_desc: bool = Query(True),
    skip: int = Query(0, ge=0),
    limit: int = Query(settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE),
    partial: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render search results page.
    """
    search_service = SearchService(db)
    tag_service = TagService(db)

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

    # Get popular tags
    popular_tags = await tag_service.get_popular_tags(limit=20)

    # For partial requests (infinite scroll), return just the media cards
    if partial:
        return templates.TemplateResponse(
            "partials/media_cards.html",
            {
                "request": request,
                "items": items,
                "total": total,
                "skip": skip,
                "limit": limit,
                "filters": {
                    "q": q,
                    "tag_names": tag_names,
                    "media_type": media_type,
                    "shot_at_from": shot_at_from,
                    "shot_at_to": shot_at_to,
                    "order_by": order_by,
                    "order_desc": order_desc,
                },
                "show_actions": current_user is not None,
                "current_user_id": current_user.id if current_user else None,
            },
        )

    return templates.TemplateResponse(
        "search/results.html",
        {
            "request": request,
            "items": items,
            "total": total,
            "skip": skip,
            "limit": limit,
            "filters": {
                "q": q,
                "tag_ids": tag_ids,
                "tag_names": tag_names,
                "media_type": media_type,
                "user_id": user_id,
                "shot_at_from": shot_at_from,
                "shot_at_to": shot_at_to,
                "created_at_from": created_at_from,
                "created_at_to": created_at_to,
                "order_by": order_by,
                "order_desc": order_desc,
            },
            "popular_tags": popular_tags,
            "show_actions": current_user is not None,
            "current_user_id": current_user.id if current_user else None,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


# ============================================================
# Company Pages (担当C)
# ============================================================


@router.get("/company/own", response_class=HTMLResponse)
async def own_company_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render own company info page.
    """
    company_service = CompanyService(db)

    company = None
    locations = []
    media_count = 0
    report_count = 0
    location_count = 0

    try:
        company = await company_service.get_own_company()
        if company:
            locations = await company_service.get_company_locations(company.id)
            location_count = len(locations)
            # Get statistics (placeholder)
            media_count = 0
            report_count = 0
    except NotFoundError:
        pass  # company remains None

    return templates.TemplateResponse(
        "company/own.html",
        {
            "request": request,
            "company": company,
            "locations": locations,
            "media_count": media_count,
            "report_count": report_count,
            "location_count": location_count,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/company/competitors", response_class=HTMLResponse)
async def competitors_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render competitor companies list page.
    """
    industry_service = IndustryService(db)
    industries = await industry_service.get_industry_list()

    return templates.TemplateResponse(
        "company/competitors.html",
        {
            "request": request,
            "industries": industries,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/company/{company_id}", response_class=HTMLResponse)
async def company_detail_page(
    request: Request,
    company_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render company detail page.
    """
    company_service = CompanyService(db)

    company = await company_service.get_company(company_id)
    if not company:
        raise NotFoundError("会社", str(company_id))

    locations = await company_service.get_company_locations(company_id)

    # Get statistics (placeholder)
    media_count = 0
    report_count = 0
    location_count = len(locations)

    return templates.TemplateResponse(
        "company/competitor_detail.html",
        {
            "request": request,
            "company": company,
            "locations": locations,
            "media_count": media_count,
            "report_count": report_count,
            "location_count": location_count,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/market/customers", response_class=HTMLResponse)
async def customers_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render customer companies list page.
    """
    industry_service = IndustryService(db)
    industries = await industry_service.get_industry_list()

    return templates.TemplateResponse(
        "market/customers.html",
        {
            "request": request,
            "industries": industries,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


# ============================================================
# Report Pages (担当C)
# ============================================================


@router.get("/report", response_class=HTMLResponse)
async def report_list_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render report list page.
    """
    company_service = CompanyService(db)
    companies = await company_service.get_company_list()

    return templates.TemplateResponse(
        "report/list.html",
        {
            "request": request,
            "companies": companies,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/report/new", response_class=HTMLResponse)
async def report_new_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render new report page.
    """
    company_service = CompanyService(db)
    companies = await company_service.get_company_list()

    return templates.TemplateResponse(
        "report/edit.html",
        {
            "request": request,
            "report": None,
            "companies": companies,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/report/{report_id}", response_class=HTMLResponse)
async def report_detail_page(
    request: Request,
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render report detail page.
    """
    report_service = ReportService(db)

    report = await report_service.get_report(report_id)
    if not report:
        raise NotFoundError("レポート", str(report_id))

    return templates.TemplateResponse(
        "report/detail.html",
        {
            "request": request,
            "report": report,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/report/{report_id}/edit", response_class=HTMLResponse)
async def report_edit_page(
    request: Request,
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render report edit page.
    """
    report_service = ReportService(db)
    company_service = CompanyService(db)

    report = await report_service.get_report(report_id)
    if not report:
        raise NotFoundError("レポート", str(report_id))

    companies = await company_service.get_company_list()

    return templates.TemplateResponse(
        "report/edit.html",
        {
            "request": request,
            "report": report,
            "companies": companies,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


# ============================================================
# Industry / Usage Pages (担当C)
# ============================================================


@router.get("/industry", response_class=HTMLResponse)
async def industry_list_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render industry list page.
    """
    return templates.TemplateResponse(
        "industry/list.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/industry/usages", response_class=HTMLResponse)
async def usages_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render usages list page.
    """
    industry_service = IndustryService(db)
    industries = await industry_service.get_industry_list()

    return templates.TemplateResponse(
        "industry/usages.html",
        {
            "request": request,
            "industries": industries,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


# ============================================================
# Static Pages (ヘルプ・利用規約・プライバシーポリシー)
# ============================================================


@router.get("/help", response_class=HTMLResponse)
async def help_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render help page.
    """
    return templates.TemplateResponse(
        "pages/help.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/terms", response_class=HTMLResponse)
async def terms_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render terms of service page.
    """
    return templates.TemplateResponse(
        "pages/terms.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/privacy", response_class=HTMLResponse)
async def privacy_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render privacy policy page.
    """
    return templates.TemplateResponse(
        "pages/privacy.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


# ============================================================
# Additional Pages (ギャラリー・ランキング・メディア登録)
# ============================================================


@router.get("/gallery", response_class=HTMLResponse)
async def gallery_page(
    request: Request,
    media_type: Optional[str] = Query(None),
    order_by: str = Query("created_at"),
    order_desc: bool = Query(True),
    skip: int = Query(0, ge=0),
    limit: int = Query(settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render gallery page (alias for media list).
    """
    search_service = SearchService(db)

    items, total = await search_service.search_media(
        media_type=media_type,
        order_by=order_by,
        order_desc=order_desc,
        skip=skip,
        limit=limit,
    )

    return templates.TemplateResponse(
        "media/list.html",
        {
            "request": request,
            "items": items,
            "total": total,
            "skip": skip,
            "limit": limit,
            "load_more_url": "/gallery",
            "show_actions": current_user is not None,
            "current_user_id": current_user.id if current_user else None,
            "current_user": current_user,
            "filters": {
                "media_type": media_type,
                "order_by": order_by,
                "order_desc": order_desc,
            },
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/ranking", response_class=HTMLResponse)
async def ranking_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render ranking page.
    """
    return templates.TemplateResponse(
        "ranking/index.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


# ============================================================
# Favorites Page
# ============================================================


@router.get("/favorites", response_class=HTMLResponse)
async def favorites_page(
    request: Request,
    skip: int = Query(0, ge=0),
    limit: int = Query(settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render favorites page.
    """
    items = []
    total = 0

    if current_user:
        social_service = SocialService(db)
        items = await social_service.get_user_favorites(
            user_id=current_user.id,
            skip=skip,
            limit=limit,
        )
        total = await social_service.get_user_favorites_count(current_user.id)

    return templates.TemplateResponse(
        "favorites/index.html",
        {
            "request": request,
            "items": items,
            "total": total,
            "skip": skip,
            "limit": limit,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/profile", response_class=HTMLResponse)
async def profile_redirect(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Redirect /profile to /auth/profile.
    """
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/auth/profile", status_code=302)


# ============================================================
# Admin Pages
# ============================================================


@router.get("/admin/users", response_class=HTMLResponse)
async def admin_users_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render admin users management page.
    """
    # Check if user is admin
    if not current_user or getattr(current_user, "role", None) != "admin":
        raise NotFoundError("ページ", "admin/users")

    return templates.TemplateResponse(
        "admin/users.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/admin/dashboard", response_class=HTMLResponse)
async def admin_dashboard_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render admin dashboard page.
    """
    # Check if user is admin
    if not current_user or getattr(current_user, "role", None) != "admin":
        raise NotFoundError("ページ", "admin/dashboard")

    return templates.TemplateResponse(
        "admin/dashboard.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/admin/users/list", response_class=HTMLResponse)
async def admin_users_list_partial(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    include_inactive: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Return HTML partial for user list (used by HTMX).
    """
    # Check if user is admin
    if not current_user or getattr(current_user, "role", None) != "admin":
        raise NotFoundError("ページ", "admin/users/list")

    user_service = UserService(db)
    users, total = await user_service.get_users(
        page=page,
        page_size=page_size,
        include_inactive=include_inactive,
    )

    return templates.TemplateResponse(
        "partials/user_list.html",
        {
            "request": request,
            "users": users,
            "total": total,
            "page": page,
            "page_size": page_size,
            "current_user": current_user,
        },
    )


@router.get("/glossary", response_class=HTMLResponse)
async def glossary_page(
    request: Request,
    page: int = Query(1, ge=1),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render glossary list page.
    """
    page_size = 50
    glossary_service = GlossaryService(db)
    glossaries = await glossary_service.get_glossaries(
        search=search,
        limit=page_size,
        skip=(page - 1) * page_size,
        include_creator=True,
    )
    total = await glossary_service.count_glossaries(search=search)

    # Group glossaries by first letter for index
    index = {}
    for g in glossaries:
        first_char = g.term[0].upper() if g.term else "#"
        if not first_char.isalpha():
            first_char = "#"
        if first_char not in index:
            index[first_char] = []
        index[first_char].append(g)

    return templates.TemplateResponse(
        "glossary/index.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
            "glossaries": glossaries,
            "index": dict(sorted(index.items())),
            "total": total,
            "page": page,
            "page_size": page_size,
            "search": search,
        },
    )


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render dashboard page (KPI visualization).
    """
    return templates.TemplateResponse(
        "dashboard/index.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


# ============================================================
# Company Pages (Competitors & Customers)
# ============================================================


@router.get("/competitors", response_class=HTMLResponse)
async def competitors_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render competitors list page.
    """
    return templates.TemplateResponse(
        "company/competitors.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.get("/customers", response_class=HTMLResponse)
async def customers_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render customers list page.
    """
    industry_service = IndustryService(db)
    industries = await industry_service.get_industry_list(skip=0, limit=100)

    return templates.TemplateResponse(
        "market/customers.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
            "industries": industries,
        },
    )


# ============================================================
# Usage Pages
# ============================================================


@router.get("/usages", response_class=HTMLResponse)
async def usages_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render usages list page.
    """
    industry_service = IndustryService(db)
    industries = await industry_service.get_industry_list(skip=0, limit=100)

    return templates.TemplateResponse(
        "industry/usages.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
            "industries": industries,
        },
    )


# ============================================================
# Report Pages
# ============================================================


@router.get("/reports", response_class=HTMLResponse)
async def reports_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Render reports list page.
    """
    company_service = CompanyService(db)
    companies = await company_service.get_company_list(skip=0, limit=100)

    return templates.TemplateResponse(
        "report/list.html",
        {
            "request": request,
            "current_user": current_user,
            "csrf_token": getattr(request.state, "csrf_token", ""),
            "companies": companies,
        },
    )
