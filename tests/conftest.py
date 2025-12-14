"""
Test Configuration and Fixtures.

テストの共通設定とフィクスチャを定義する。
"""

import asyncio
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.utils.password import hash_password

# Import all models to ensure they are registered with Base.metadata
from app.models import (
    Comment,
    CommentLike,
    Company,
    CompanyLocation,
    Favorite,
    Glossary,
    Highlight,
    Industry,
    Like,
    Media,
    MediaCompany,
    MediaReport,
    MediaTag,
    MediaUsage,
    Notification,
    Recommended,
    Report,
    ReportCompany,
    ReportVisitor,
    Survey,
    SurveyQuestion,
    SurveyResponse,
    Tag,
    Usage,
    User,
    ViewHistory,
)

# Test database URL (use different database for tests)
# Append "_test" to the database name
import re
_db_url = settings.DATABASE_URL
_match = re.search(r'/([^/]+)$', _db_url)
if _match:
    _db_name = _match.group(1)
    TEST_DATABASE_URL = _db_url.replace(f"/{_db_name}", f"/{_db_name}_test")
else:
    TEST_DATABASE_URL = _db_url + "_test"

# Create test engine with NullPool to avoid connection pool issues
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=NullPool,
)

# Create test session factory
TestAsyncSession = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Create a fresh database session for each test.

    Creates tables on first run. No cleanup between tests - tests should
    handle their own data isolation via unique values or be resilient.
    """
    # Ensure tables exist
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestAsyncSession() as session:
        yield session
        # Rollback any pending changes from this session
        await session.rollback()


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    Create test HTTP client.

    Overrides the database dependency to use the test session.
    """

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create a test user with unique email."""
    import uuid
    unique_id = uuid.uuid4().hex[:8]
    user = User(
        username=f"testuser_{unique_id}",
        email=f"test_{unique_id}@example.com",
        password_hash=hash_password("Test1234"),
        display_name="Test User",
        role="user",
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession) -> User:
    """Create an admin test user with unique email."""
    import uuid
    unique_id = uuid.uuid4().hex[:8]
    user = User(
        username=f"admin_{unique_id}",
        email=f"admin_{unique_id}@example.com",
        password_hash=hash_password("Admin1234"),
        display_name="Admin User",
        role="admin",
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, test_user: User) -> dict[str, str]:
    """
    Get authentication headers for test user.

    Logs in the test user and returns headers with session cookie and CSRF token.
    """
    response = await client.post(
        "/api/auth/login",
        json={"username": test_user.username, "password": "Test1234"},
    )
    assert response.status_code == 200, f"Login failed: {response.text}"

    # Get session cookie
    cookies = response.cookies
    session_cookie = f"session_id={cookies.get('session_id')}"

    # Get CSRF token
    csrf_response = await client.get(
        "/api/auth/csrf-token",
        headers={"Cookie": session_cookie},
    )
    csrf_token = csrf_response.json().get("csrf_token", "") if csrf_response.status_code == 200 else ""

    return {
        "Cookie": session_cookie,
        "X-CSRF-Token": csrf_token,
    }


@pytest_asyncio.fixture
async def admin_headers(client: AsyncClient, admin_user: User) -> dict[str, str]:
    """
    Get authentication headers for admin user.

    Logs in the admin user and returns headers with session cookie and CSRF token.
    """
    response = await client.post(
        "/api/auth/login",
        json={"username": admin_user.username, "password": "Admin1234"},
    )
    assert response.status_code == 200, f"Login failed: {response.text}"

    # Get session cookie
    cookies = response.cookies
    session_cookie = f"session_id={cookies.get('session_id')}"

    # Get CSRF token
    csrf_response = await client.get(
        "/api/auth/csrf-token",
        headers={"Cookie": session_cookie},
    )
    csrf_token = csrf_response.json().get("csrf_token", "") if csrf_response.status_code == 200 else ""

    return {
        "Cookie": session_cookie,
        "X-CSRF-Token": csrf_token,
    }
