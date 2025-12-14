"""
Social API Tests.

いいね・お気に入り・閲覧履歴関連APIのテスト。
"""

import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.favorite import Favorite
from app.models.like import Like
from app.models.media import Media
from app.models.user import User
from app.models.view_history import ViewHistory


@pytest_asyncio.fixture
async def test_media(db_session: AsyncSession, test_user: User) -> Media:
    """Create a test media."""
    media = Media(
        user_id=test_user.id,
        type="image",
        file_path="C:/test/image.jpg",
        title="Test Image",
        view_count=10,
    )
    db_session.add(media)
    await db_session.commit()
    await db_session.refresh(media)
    return media


@pytest_asyncio.fixture
async def other_user(db_session: AsyncSession) -> User:
    """Create another test user."""
    from app.utils.password import hash_password

    user = User(
        username="otheruser",
        email="other@example.com",
        password_hash=hash_password("Other1234"),
        display_name="Other User",
        role="user",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def other_user_media(db_session: AsyncSession, other_user: User) -> Media:
    """Create media owned by other user."""
    media = Media(
        user_id=other_user.id,
        type="image",
        file_path="C:/test/other_image.jpg",
        title="Other User Image",
        view_count=5,
    )
    db_session.add(media)
    await db_session.commit()
    await db_session.refresh(media)
    return media


class TestLikeToggle:
    """Test like toggle functionality."""

    @pytest.mark.asyncio
    async def test_toggle_like_on(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
    ):
        """Test toggling like on."""
        response = await client.post(
            f"/api/social/likes/{other_user_media.id}/toggle",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_liked"] is True
        assert data["like_count"] >= 1

    @pytest.mark.asyncio
    async def test_toggle_like_off(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
        db_session: AsyncSession,
    ):
        """Test toggling like off."""
        # First add a like
        like = Like(user_id=test_user.id, media_id=other_user_media.id)
        db_session.add(like)
        await db_session.commit()

        # Toggle off
        response = await client.post(
            f"/api/social/likes/{other_user_media.id}/toggle",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_liked"] is False


class TestLikeAdd:
    """Test like add functionality."""

    @pytest.mark.asyncio
    async def test_add_like(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
    ):
        """Test adding like."""
        response = await client.post(
            f"/api/social/likes/{other_user_media.id}",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_liked"] is True

    @pytest.mark.asyncio
    async def test_add_like_duplicate(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
        db_session: AsyncSession,
    ):
        """Test adding duplicate like."""
        # First add a like
        like = Like(user_id=test_user.id, media_id=other_user_media.id)
        db_session.add(like)
        await db_session.commit()

        # Try to add again
        response = await client.post(
            f"/api/social/likes/{other_user_media.id}",
            params={"user_id": str(test_user.id)},
        )
        # Should succeed but not create duplicate
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_add_like_media_not_found(
        self,
        client: AsyncClient,
        test_user: User,
    ):
        """Test adding like to non-existent media."""
        fake_id = uuid.uuid4()
        response = await client.post(
            f"/api/social/likes/{fake_id}",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 404


class TestLikeRemove:
    """Test like remove functionality."""

    @pytest.mark.asyncio
    async def test_remove_like(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
        db_session: AsyncSession,
    ):
        """Test removing like."""
        # First add a like
        like = Like(user_id=test_user.id, media_id=other_user_media.id)
        db_session.add(like)
        await db_session.commit()

        response = await client.delete(
            f"/api/social/likes/{other_user_media.id}",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_liked"] is False


class TestLikeStatus:
    """Test like status functionality."""

    @pytest.mark.asyncio
    async def test_get_like_status_not_liked(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
    ):
        """Test getting like status when not liked."""
        response = await client.get(
            f"/api/social/likes/{other_user_media.id}/status",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_liked"] is False
        assert data["like_count"] == 0

    @pytest.mark.asyncio
    async def test_get_like_status_liked(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
        db_session: AsyncSession,
    ):
        """Test getting like status when liked."""
        # Add a like
        like = Like(user_id=test_user.id, media_id=other_user_media.id)
        db_session.add(like)
        await db_session.commit()

        response = await client.get(
            f"/api/social/likes/{other_user_media.id}/status",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_liked"] is True
        assert data["like_count"] >= 1


class TestFavoriteToggle:
    """Test favorite toggle functionality."""

    @pytest.mark.asyncio
    async def test_toggle_favorite_on(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
    ):
        """Test toggling favorite on."""
        response = await client.post(
            f"/api/social/favorites/{other_user_media.id}/toggle",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_favorited"] is True

    @pytest.mark.asyncio
    async def test_toggle_favorite_off(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
        db_session: AsyncSession,
    ):
        """Test toggling favorite off."""
        # First add a favorite
        favorite = Favorite(user_id=test_user.id, media_id=other_user_media.id)
        db_session.add(favorite)
        await db_session.commit()

        response = await client.post(
            f"/api/social/favorites/{other_user_media.id}/toggle",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_favorited"] is False


class TestFavoriteList:
    """Test favorite list functionality."""

    @pytest.mark.asyncio
    async def test_get_user_favorites_empty(
        self,
        client: AsyncClient,
        test_user: User,
    ):
        """Test getting empty favorites list."""
        response = await client.get(
            "/api/social/favorites",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_get_user_favorites_with_items(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
        db_session: AsyncSession,
    ):
        """Test getting favorites list with items."""
        # Add favorites
        favorite = Favorite(user_id=test_user.id, media_id=other_user_media.id)
        db_session.add(favorite)
        await db_session.commit()

        response = await client.get(
            "/api/social/favorites",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) >= 1
        assert data["total"] >= 1


class TestSocialStats:
    """Test social stats functionality."""

    @pytest.mark.asyncio
    async def test_get_social_stats(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
        db_session: AsyncSession,
    ):
        """Test getting social stats."""
        # Add like and favorite
        like = Like(user_id=test_user.id, media_id=other_user_media.id)
        favorite = Favorite(user_id=test_user.id, media_id=other_user_media.id)
        db_session.add(like)
        db_session.add(favorite)
        await db_session.commit()

        response = await client.get(
            f"/api/social/stats/{other_user_media.id}",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["like_count"] >= 1
        assert data["favorite_count"] >= 1
        assert data["is_liked"] is True
        assert data["is_favorited"] is True

    @pytest.mark.asyncio
    async def test_get_social_stats_without_user(
        self,
        client: AsyncClient,
        other_user_media: Media,
    ):
        """Test getting social stats without user context."""
        response = await client.get(f"/api/social/stats/{other_user_media.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["is_liked"] is False
        assert data["is_favorited"] is False


class TestViewRecording:
    """Test view recording functionality."""

    @pytest.mark.asyncio
    async def test_record_view(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
    ):
        """Test recording a view."""
        response = await client.post(
            f"/api/social/views/{other_user_media.id}",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["view_counted"] is True
        assert data["view_count"] >= 6  # Original 5 + 1

    @pytest.mark.asyncio
    async def test_record_view_owner(
        self,
        client: AsyncClient,
        test_media: Media,
        test_user: User,
    ):
        """Test that owner's view is not counted."""
        response = await client.post(
            f"/api/social/views/{test_media.id}",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["view_counted"] is False

    @pytest.mark.asyncio
    async def test_record_view_duplicate_within_hour(
        self,
        client: AsyncClient,
        other_user_media: Media,
        test_user: User,
        db_session: AsyncSession,
    ):
        """Test that duplicate view within hour is not counted."""
        # Add recent view
        view = ViewHistory(user_id=test_user.id, media_id=other_user_media.id)
        db_session.add(view)
        await db_session.commit()

        response = await client.post(
            f"/api/social/views/{other_user_media.id}",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["view_counted"] is False

    @pytest.mark.asyncio
    async def test_record_view_media_not_found(
        self,
        client: AsyncClient,
        test_user: User,
    ):
        """Test recording view for non-existent media."""
        fake_id = uuid.uuid4()
        response = await client.post(
            f"/api/social/views/{fake_id}",
            params={"user_id": str(test_user.id)},
        )
        assert response.status_code == 404
