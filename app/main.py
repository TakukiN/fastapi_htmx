"""
FastAPI Application Entry Point.

画像・動画共有システムのメインアプリケーション。
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.database import engine
from app.exceptions import AppException


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan handler.

    Handles startup and shutdown events.

    Args:
        app: FastAPI application instance.

    Yields:
        None
    """
    # Startup
    print(f"Starting {settings.APP_NAME}...")
    yield
    # Shutdown
    print(f"Shutting down {settings.APP_NAME}...")
    await engine.dispose()


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        FastAPI: Configured application instance.
    """
    app = FastAPI(
        title=settings.APP_NAME,
        description="画像・動画共有システム API",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/api/docs" if settings.DEBUG else None,
        redoc_url="/api/redoc" if settings.DEBUG else None,
        openapi_url="/api/openapi.json" if settings.DEBUG else None,
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.DEBUG else settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount static files
    app.mount("/static", StaticFiles(directory="static"), name="static")

    # Configure templates
    templates = Jinja2Templates(directory="templates")
    app.state.templates = templates

    # Register exception handlers
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        """Handle application-specific exceptions."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )

    # Health check endpoint
    @app.get("/health", tags=["Health"])
    async def health_check() -> dict[str, str]:
        """
        Health check endpoint.

        Returns:
            dict: Health status.
        """
        return {"status": "healthy"}

    # Favicon endpoint
    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon():
        """Serve favicon."""
        return FileResponse("static/favicon.ico")

    # Register routers
    from app.routers import auth, company, industry, report, user, youtube, blip2, similarity
    from app.routers import comment, notification, ranking, dashboard
    from app.routers import glossary, highlight, survey, admin
    from app.routers import media, tag, search, social
    from app.routers import pages

    app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
    app.include_router(user.router, prefix="/api/users", tags=["Users"])
    app.include_router(company.router)
    app.include_router(report.router)
    app.include_router(industry.router)
    app.include_router(industry.usages_router)
    app.include_router(youtube.router)
    app.include_router(blip2.router)
    app.include_router(similarity.router)

    # Media routers (担当B)
    # IMPORTANT: upload_router must be registered before router for correct route matching
    app.include_router(media.upload_router)
    app.include_router(media.router)
    app.include_router(tag.router)
    app.include_router(tag.media_tag_router)
    app.include_router(search.router)
    app.include_router(social.router)

    # Community routers (担当D)
    app.include_router(comment.router, prefix="/api", tags=["Comments"])
    app.include_router(notification.router, prefix="/api", tags=["Notifications"])
    app.include_router(ranking.router, prefix="/api", tags=["Rankings"])
    app.include_router(dashboard.router, prefix="/api", tags=["Dashboard"])
    app.include_router(glossary.router, prefix="/api", tags=["Glossary"])
    app.include_router(highlight.router, prefix="/api", tags=["Highlights"])
    app.include_router(survey.router, prefix="/api", tags=["Surveys"])
    app.include_router(admin.router, prefix="/api", tags=["Admin"])

    # HTML Pages router
    app.include_router(pages.router, tags=["Pages"])

    return app


app = create_app()
