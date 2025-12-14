"""
Search API Tests.

検索関連APIのテスト。
"""

from datetime import datetime, timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media import Media
from app.models.tag import Tag
from app.models.media_tag import MediaTag
from app.models.user import User


@pytest_asyncio.fixture
async def searchable_media(db_session: AsyncSession, test_user: User) -> list[Media]:
    """Create searchable test media with various attributes."""
    now = datetime.utcnow()
    media_list = []

    # Image with specific title
    m1 = Media(
        user_id=test_user.id,
        type="image",
        file_path="C:/test/photo1.jpg",
        title="Beautiful sunset photo",
        description="A beautiful sunset taken at the beach",
        shot_at=now - timedelta(days=10),
        view_count=100,
    )
    db_session.add(m1)
    media_list.append(m1)

    # Video
    m2 = Media(
        user_id=test_user.id,
        type="video",
        file_path="C:/test/video1.mp4",
        title="Company presentation",
        description="Annual company presentation video",
        shot_at=now - timedelta(days=5),
        view_count=50,
    )
    db_session.add(m2)
    media_list.append(m2)

    # YouTube
    m3 = Media(
        user_id=test_user.id,
        type="youtube",
        youtube_video_id="abc123",
        title="Tutorial video",
        description="How to use our product",
        view_count=200,
    )
    db_session.add(m3)
    media_list.append(m3)

    # Image with different date
    m4 = Media(
        user_id=test_user.id,
        type="image",
        file_path="C:/test/photo2.jpg",
        title="Mountain landscape",
        description="Snow-capped mountains in winter",
        shot_at=now - timedelta(days=30),
        view_count=75,
    )
    db_session.add(m4)
    media_list.append(m4)

    await db_session.commit()
    for m in media_list:
        await db_session.refresh(m)

    return media_list


@pytest_asyncio.fixture
async def searchable_media_with_tags(
    db_session: AsyncSession, searchable_media: list[Media]
) -> tuple[list[Media], list[Tag]]:
    """Add tags to searchable media."""
    # Create tags
    tags = []
    tag_names = ["nature", "sunset", "company", "tutorial", "mountain", "photo"]
    for name in tag_names:
        tag = Tag(name=name)
        db_session.add(tag)
        tags.append(tag)
    await db_session.flush()

    # Assign tags
    # m1 (sunset photo): nature, sunset, photo
    for tag in [tags[0], tags[1], tags[5]]:
        db_session.add(MediaTag(media_id=searchable_media[0].id, tag_id=tag.id))

    # m2 (company): company
    db_session.add(MediaTag(media_id=searchable_media[1].id, tag_id=tags[2].id))

    # m3 (tutorial): tutorial
    db_session.add(MediaTag(media_id=searchable_media[2].id, tag_id=tags[3].id))

    # m4 (mountain): nature, mountain, photo
    for tag in [tags[0], tags[4], tags[5]]:
        db_session.add(MediaTag(media_id=searchable_media[3].id, tag_id=tag.id))

    await db_session.commit()
    return searchable_media, tags


class TestKeywordSearch:
    """Test keyword search functionality."""

    @pytest.mark.asyncio
    async def test_search_by_title(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test searching by title keyword."""
        response = await client.get("/api/search?q=sunset")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert any("sunset" in item["title"].lower() for item in data["items"])

    @pytest.mark.asyncio
    async def test_search_by_description(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test searching by description keyword."""
        response = await client.get("/api/search?q=beach")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

    @pytest.mark.asyncio
    async def test_search_no_results(self, client: AsyncClient):
        """Test search with no results."""
        response = await client.get("/api/search?q=nonexistentterm12345")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []


class TestMediaTypeFilter:
    """Test media type filtering."""

    @pytest.mark.asyncio
    async def test_filter_images(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test filtering by image type."""
        response = await client.get("/api/search?media_type=image")
        assert response.status_code == 200
        data = response.json()
        assert all(item["type"] == "image" for item in data["items"])

    @pytest.mark.asyncio
    async def test_filter_videos(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test filtering by video type."""
        response = await client.get("/api/search?media_type=video")
        assert response.status_code == 200
        data = response.json()
        assert all(item["type"] == "video" for item in data["items"])

    @pytest.mark.asyncio
    async def test_filter_youtube(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test filtering by YouTube type."""
        response = await client.get("/api/search?media_type=youtube")
        assert response.status_code == 200
        data = response.json()
        assert all(item["type"] == "youtube" for item in data["items"])


class TestTagSearch:
    """Test tag-based search."""

    @pytest.mark.asyncio
    async def test_search_by_tag_name(
        self,
        client: AsyncClient,
        searchable_media_with_tags: tuple[list[Media], list[Tag]],
    ):
        """Test searching by tag name."""
        response = await client.get("/api/search?tag_names=nature")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 2  # m1 and m4 have nature tag

    @pytest.mark.asyncio
    async def test_search_by_multiple_tags(
        self,
        client: AsyncClient,
        searchable_media_with_tags: tuple[list[Media], list[Tag]],
    ):
        """Test searching by multiple tags (AND)."""
        response = await client.get("/api/search?tag_names=nature,photo")
        assert response.status_code == 200
        data = response.json()
        # Should return media that have BOTH tags
        assert data["total"] >= 2


class TestDateRangeSearch:
    """Test date range search."""

    @pytest.mark.asyncio
    async def test_search_by_shot_date_range(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test searching by shot date range."""
        now = datetime.utcnow()
        from_date = (now - timedelta(days=15)).isoformat()
        to_date = now.isoformat()

        response = await client.get(
            f"/api/search?shot_at_from={from_date}&shot_at_to={to_date}"
        )
        assert response.status_code == 200
        data = response.json()
        # m1 (10 days ago) and m2 (5 days ago) should match
        assert data["total"] >= 2


class TestSorting:
    """Test search result sorting."""

    @pytest.mark.asyncio
    async def test_sort_by_view_count(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test sorting by view count."""
        response = await client.get("/api/search?order_by=view_count&order_desc=true")
        assert response.status_code == 200
        data = response.json()
        if len(data["items"]) >= 2:
            # First item should have more views than second
            assert data["items"][0]["view_count"] >= data["items"][1]["view_count"]

    @pytest.mark.asyncio
    async def test_sort_by_created_at_asc(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test sorting by created date ascending."""
        response = await client.get("/api/search?order_by=created_at&order_desc=false")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) > 0


class TestPagination:
    """Test search pagination."""

    @pytest.mark.asyncio
    async def test_pagination(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test search pagination."""
        response = await client.get("/api/search?skip=0&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 2
        assert data["skip"] == 0
        assert data["limit"] == 2

    @pytest.mark.asyncio
    async def test_pagination_skip(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test search pagination with skip."""
        response = await client.get("/api/search?skip=2&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert data["skip"] == 2


class TestFulltextSearch:
    """Test fulltext search endpoint."""

    @pytest.mark.asyncio
    async def test_fulltext_search(
        self,
        client: AsyncClient,
        searchable_media_with_tags: tuple[list[Media], list[Tag]],
    ):
        """Test fulltext search across title, description, and tags."""
        response = await client.get("/api/search/fulltext?q=sunset")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1


class TestRecentMedia:
    """Test recent media endpoint."""

    @pytest.mark.asyncio
    async def test_get_recent_media(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test getting recent media."""
        response = await client.get("/api/search/recent?limit=3")
        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 3


class TestPopularMedia:
    """Test popular media endpoint."""

    @pytest.mark.asyncio
    async def test_get_popular_media(
        self, client: AsyncClient, searchable_media: list[Media]
    ):
        """Test getting popular media."""
        response = await client.get("/api/search/popular?limit=3")
        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 3
        if len(data) >= 2:
            # Should be sorted by view count descending
            assert data[0]["view_count"] >= data[1]["view_count"]
