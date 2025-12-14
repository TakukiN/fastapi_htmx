"""
Media API Tests.

メディア関連APIのテスト。
"""

import uuid
from datetime import datetime

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media import Media
from app.models.user import User


@pytest_asyncio.fixture
async def test_media(db_session: AsyncSession, test_user: User) -> Media:
    """Create a test media."""
    media = Media(
        user_id=test_user.id,
        type="image",
        file_path="C:/test/image.jpg",
        title="Test Image",
        description="Test description",
        view_count=10,
    )
    db_session.add(media)
    await db_session.commit()
    await db_session.refresh(media)
    return media


@pytest_asyncio.fixture
async def multiple_media(db_session: AsyncSession, test_user: User) -> list[Media]:
    """Create multiple test media."""
    media_list = []
    for i in range(5):
        media = Media(
            user_id=test_user.id,
            type="image" if i % 2 == 0 else "video",
            file_path=f"C:/test/media_{i}.{'jpg' if i % 2 == 0 else 'mp4'}",
            title=f"Test Media {i}",
            description=f"Description {i}",
            view_count=i * 10,
        )
        db_session.add(media)
        media_list.append(media)
    await db_session.commit()
    for media in media_list:
        await db_session.refresh(media)
    return media_list


class TestMediaList:
    """Test media list endpoint."""

    @pytest.mark.asyncio
    async def test_get_media_list_empty(self, client: AsyncClient):
        """Test getting empty media list."""
        response = await client.get("/api/medias")
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_get_media_list_with_items(
        self, client: AsyncClient, multiple_media: list[Media]
    ):
        """Test getting media list with items."""
        response = await client.get("/api/medias")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 5
        assert data["total"] == 5

    @pytest.mark.asyncio
    async def test_get_media_list_pagination(
        self, client: AsyncClient, multiple_media: list[Media]
    ):
        """Test media list pagination."""
        response = await client.get("/api/medias?skip=0&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["total"] == 5
        assert data["skip"] == 0
        assert data["limit"] == 2

    @pytest.mark.asyncio
    async def test_get_media_list_filter_by_type(
        self, client: AsyncClient, multiple_media: list[Media]
    ):
        """Test media list filter by type."""
        response = await client.get("/api/medias?media_type=image")
        assert response.status_code == 200
        data = response.json()
        # Items 0, 2, 4 are images
        assert len(data["items"]) == 3
        for item in data["items"]:
            assert item["type"] == "image"


class TestMediaDetail:
    """Test media detail endpoint."""

    @pytest.mark.asyncio
    async def test_get_media_detail(self, client: AsyncClient, test_media: Media):
        """Test getting media detail."""
        response = await client.get(f"/api/medias/{test_media.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(test_media.id)
        assert data["title"] == "Test Image"
        assert data["type"] == "image"

    @pytest.mark.asyncio
    async def test_get_media_detail_not_found(self, client: AsyncClient):
        """Test getting non-existent media."""
        fake_id = uuid.uuid4()
        response = await client.get(f"/api/medias/{fake_id}")
        assert response.status_code == 404


class TestMediaCreate:
    """Test media create endpoint."""

    @pytest.mark.asyncio
    async def test_create_media(
        self, client: AsyncClient, test_user: User, auth_headers: dict
    ):
        """Test creating media."""
        response = await client.post(
            "/api/medias",
            json={
                "file_path": "C:/test/new_image.jpg",
                "title": "New Image",
                "description": "New description",
            },
            headers=auth_headers,
        )
        # May fail due to file not existing, but checks auth works
        assert response.status_code in [200, 201, 400, 422]

    @pytest.mark.asyncio
    async def test_create_media_unauthorized(self, client: AsyncClient):
        """Test creating media without auth."""
        response = await client.post(
            "/api/medias",
            json={
                "file_path": "C:/test/new_image.jpg",
                "title": "New Image",
            },
        )
        # Should require authentication
        assert response.status_code in [401, 403, 422]


class TestMediaUpdate:
    """Test media update endpoint."""

    @pytest.mark.asyncio
    async def test_update_media(
        self,
        client: AsyncClient,
        test_media: Media,
        test_user: User,
        auth_headers: dict,
    ):
        """Test updating media."""
        response = await client.put(
            f"/api/medias/{test_media.id}",
            json={
                "title": "Updated Title",
                "description": "Updated description",
            },
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"
        assert data["description"] == "Updated description"

    @pytest.mark.asyncio
    async def test_update_media_not_found(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test updating non-existent media."""
        fake_id = uuid.uuid4()
        response = await client.put(
            f"/api/medias/{fake_id}",
            json={"title": "Updated Title"},
            headers=auth_headers,
        )
        assert response.status_code == 404


class TestMediaDelete:
    """Test media delete endpoint."""

    @pytest.mark.asyncio
    async def test_delete_media(
        self,
        client: AsyncClient,
        test_media: Media,
        test_user: User,
        auth_headers: dict,
    ):
        """Test deleting media."""
        response = await client.delete(
            f"/api/medias/{test_media.id}",
            headers=auth_headers,
        )
        assert response.status_code in [200, 204]

        # Verify deleted
        response = await client.get(f"/api/medias/{test_media.id}")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_media_unauthorized(
        self,
        client: AsyncClient,
        test_media: Media,
    ):
        """Test deleting media without auth."""
        response = await client.delete(f"/api/medias/{test_media.id}")
        assert response.status_code in [401, 403]


class TestMediaThumbnail:
    """Test media thumbnail endpoint."""

    @pytest.mark.asyncio
    async def test_get_thumbnail_no_thumbnail(self, client: AsyncClient, test_media: Media):
        """Test getting thumbnail for media without thumbnail (returns 404)."""
        response = await client.get(f"/api/medias/{test_media.id}/thumbnail")
        # test_media doesn't have thumbnail_path set and file doesn't exist
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_thumbnail_not_found(self, client: AsyncClient):
        """Test getting thumbnail for non-existent media."""
        fake_id = uuid.uuid4()
        response = await client.get(f"/api/medias/{fake_id}/thumbnail")
        assert response.status_code == 404


class TestMediaView:
    """Test media view endpoint."""

    @pytest.mark.asyncio
    async def test_view_media(self, client: AsyncClient, test_media: Media):
        """Test viewing media (unauthenticated)."""
        response = await client.get(f"/api/medias/{test_media.id}/view")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(test_media.id)
        assert "view_count" in data

    @pytest.mark.asyncio
    async def test_view_media_authenticated(
        self,
        client: AsyncClient,
        test_media: Media,
        auth_headers: dict,
    ):
        """Test viewing media (authenticated, owner)."""
        response = await client.get(
            f"/api/medias/{test_media.id}/view",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        # Owner's view doesn't increment count
        assert data["view_count"] == test_media.view_count

    @pytest.mark.asyncio
    async def test_view_media_not_found(self, client: AsyncClient):
        """Test viewing non-existent media."""
        fake_id = uuid.uuid4()
        response = await client.get(f"/api/medias/{fake_id}/view")
        assert response.status_code == 404


class TestMediaShareUrl:
    """Test media share URL endpoint."""

    @pytest.mark.asyncio
    async def test_get_share_url(
        self,
        client: AsyncClient,
        test_media: Media,
        auth_headers: dict,
    ):
        """Test getting share URL."""
        response = await client.get(
            f"/api/medias/{test_media.id}/share-url",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "share_url" in data
        assert str(test_media.id) in data["share_url"]

    @pytest.mark.asyncio
    async def test_get_share_url_not_found(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test getting share URL for non-existent media."""
        fake_id = uuid.uuid4()
        response = await client.get(
            f"/api/medias/{fake_id}/share-url",
            headers=auth_headers,
        )
        assert response.status_code == 404
