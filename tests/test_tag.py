"""
Tag API Tests.

タグ関連APIのテスト。
"""

import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media import Media
from app.models.tag import Tag
from app.models.media_tag import MediaTag
from app.models.user import User


@pytest_asyncio.fixture
async def test_tag(db_session: AsyncSession) -> Tag:
    """Create a test tag."""
    tag = Tag(
        name="TestTag",
        is_auto=False,
    )
    db_session.add(tag)
    await db_session.commit()
    await db_session.refresh(tag)
    return tag


@pytest_asyncio.fixture
async def multiple_tags(db_session: AsyncSession) -> list[Tag]:
    """Create multiple test tags."""
    tags = []
    for i in range(5):
        tag = Tag(
            name=f"Tag{i}",
            is_auto=i % 2 == 0,
        )
        db_session.add(tag)
        tags.append(tag)
    await db_session.commit()
    for tag in tags:
        await db_session.refresh(tag)
    return tags


@pytest_asyncio.fixture
async def test_media_with_tags(
    db_session: AsyncSession, test_user: User, multiple_tags: list[Tag]
) -> Media:
    """Create a test media with tags."""
    media = Media(
        user_id=test_user.id,
        type="image",
        file_path="C:/test/image.jpg",
        title="Test Image",
    )
    db_session.add(media)
    await db_session.flush()

    # Add first 3 tags
    for tag in multiple_tags[:3]:
        media_tag = MediaTag(media_id=media.id, tag_id=tag.id)
        db_session.add(media_tag)

    await db_session.commit()
    await db_session.refresh(media)
    return media


class TestTagList:
    """Test tag list endpoint."""

    @pytest.mark.asyncio
    async def test_get_tag_list_empty(self, client: AsyncClient):
        """Test getting empty tag list."""
        response = await client.get("/api/tags")
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_get_tag_list_with_items(
        self, client: AsyncClient, multiple_tags: list[Tag]
    ):
        """Test getting tag list with items."""
        response = await client.get("/api/tags")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 5
        assert data["total"] == 5

    @pytest.mark.asyncio
    async def test_get_tag_list_pagination(
        self, client: AsyncClient, multiple_tags: list[Tag]
    ):
        """Test tag list pagination."""
        response = await client.get("/api/tags?skip=0&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["total"] == 5


class TestTagCreate:
    """Test tag create endpoint."""

    @pytest.mark.asyncio
    async def test_create_tag(self, client: AsyncClient, auth_headers: dict):
        """Test creating tag."""
        response = await client.post(
            "/api/tags",
            json={"name": "NewTag"},
            headers=auth_headers,
        )
        assert response.status_code in [200, 201]
        data = response.json()
        assert data["name"] == "NewTag"
        assert data["is_auto"] is False

    @pytest.mark.asyncio
    async def test_create_tag_duplicate(
        self, client: AsyncClient, test_tag: Tag, auth_headers: dict
    ):
        """Test creating duplicate tag."""
        response = await client.post(
            "/api/tags",
            json={"name": "TestTag"},
            headers=auth_headers,
        )
        # Should return existing tag or conflict
        assert response.status_code in [200, 409]

    @pytest.mark.asyncio
    async def test_create_tag_invalid_name(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test creating tag with invalid name."""
        response = await client.post(
            "/api/tags",
            json={"name": ""},
            headers=auth_headers,
        )
        assert response.status_code == 422


class TestTagUpdate:
    """Test tag update endpoint."""

    @pytest.mark.asyncio
    async def test_update_tag(
        self, client: AsyncClient, test_tag: Tag, auth_headers: dict
    ):
        """Test updating tag."""
        response = await client.put(
            f"/api/tags/{test_tag.id}",
            json={"name": "UpdatedTag"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "UpdatedTag"

    @pytest.mark.asyncio
    async def test_update_tag_not_found(self, client: AsyncClient, auth_headers: dict):
        """Test updating non-existent tag."""
        fake_id = uuid.uuid4()
        response = await client.put(
            f"/api/tags/{fake_id}",
            json={"name": "UpdatedTag"},
            headers=auth_headers,
        )
        assert response.status_code == 404


class TestTagDelete:
    """Test tag delete endpoint."""

    @pytest.mark.asyncio
    async def test_delete_tag(
        self, client: AsyncClient, test_tag: Tag, auth_headers: dict
    ):
        """Test deleting tag."""
        response = await client.delete(
            f"/api/tags/{test_tag.id}",
            headers=auth_headers,
        )
        assert response.status_code in [200, 204]

    @pytest.mark.asyncio
    async def test_delete_tag_not_found(self, client: AsyncClient, auth_headers: dict):
        """Test deleting non-existent tag."""
        fake_id = uuid.uuid4()
        response = await client.delete(
            f"/api/tags/{fake_id}",
            headers=auth_headers,
        )
        assert response.status_code == 404


class TestTagSuggestion:
    """Test tag suggestion endpoint."""

    @pytest.mark.asyncio
    async def test_get_tag_suggestions(
        self, client: AsyncClient, multiple_tags: list[Tag]
    ):
        """Test getting tag suggestions."""
        response = await client.get("/api/tags/suggest?q=Tag")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0

    @pytest.mark.asyncio
    async def test_get_tag_suggestions_no_match(self, client: AsyncClient):
        """Test getting tag suggestions with no match."""
        response = await client.get("/api/tags/suggest?q=nonexistent")
        assert response.status_code == 200
        data = response.json()
        assert data["suggestions"] == []


class TestMediaTagAssociation:
    """Test media-tag association endpoints."""

    @pytest.mark.asyncio
    async def test_add_tag_to_media(
        self,
        client: AsyncClient,
        test_media_with_tags: Media,
        multiple_tags: list[Tag],
        auth_headers: dict,
    ):
        """Test adding tag to media."""
        # Add tag that's not already on media
        response = await client.post(
            f"/api/medias/{test_media_with_tags.id}/tags",
            json={"tag_names": ["NewTagForMedia"]},
            headers=auth_headers,
        )
        assert response.status_code in [200, 201]

    @pytest.mark.asyncio
    async def test_remove_tag_from_media(
        self,
        client: AsyncClient,
        test_media_with_tags: Media,
        multiple_tags: list[Tag],
        auth_headers: dict,
    ):
        """Test removing tag from media."""
        tag_id = multiple_tags[0].id
        response = await client.delete(
            f"/api/medias/{test_media_with_tags.id}/tags/{tag_id}",
            headers=auth_headers,
        )
        assert response.status_code in [200, 204]

    @pytest.mark.asyncio
    async def test_get_media_tags(
        self, client: AsyncClient, test_media_with_tags: Media
    ):
        """Test getting media's tags."""
        response = await client.get(f"/api/medias/{test_media_with_tags.id}")
        assert response.status_code == 200
        data = response.json()
        assert "tags" in data
        assert len(data["tags"]) == 3
