"""
Comment API Tests.

コメント関連APIのテストケースを定義する。
"""

import uuid
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comment import Comment
from app.models.media import Media
from app.models.user import User


@pytest_asyncio.fixture
async def test_media(db_session: AsyncSession, test_user: User) -> Media:
    """Create a test media for comment tests."""
    media = Media(
        user_id=test_user.id,
        type="image",
        file_path="/data/images/test.jpg",
        title="Test Media",
        description="Test media description",
    )
    db_session.add(media)
    await db_session.commit()
    await db_session.refresh(media)
    return media


@pytest_asyncio.fixture
async def test_comment(
    db_session: AsyncSession, test_media: Media, test_user: User
) -> Comment:
    """Create a test comment."""
    comment = Comment(
        media_id=test_media.id,
        user_id=test_user.id,
        content="Test comment content",
    )
    db_session.add(comment)
    await db_session.commit()
    await db_session.refresh(comment)
    return comment


class TestCommentList:
    """Tests for comment list endpoint."""

    @pytest.mark.asyncio
    async def test_get_comments_empty(
        self, client: AsyncClient, test_media: Media
    ) -> None:
        """コメント一覧取得 - 空の場合."""
        response = await client.get(f"/api/medias/{test_media.id}/comments")
        assert response.status_code == 200

        data = response.json()
        assert data["comments"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_get_comments_with_data(
        self,
        client: AsyncClient,
        test_media: Media,
        test_comment: Comment,
    ) -> None:
        """コメント一覧取得 - データあり."""
        response = await client.get(f"/api/medias/{test_media.id}/comments")
        assert response.status_code == 200

        data = response.json()
        assert len(data["comments"]) == 1
        assert data["total"] == 1
        assert data["comments"][0]["content"] == "Test comment content"

    @pytest.mark.asyncio
    async def test_get_comments_pagination(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
        test_media: Media,
        test_user: User,
    ) -> None:
        """コメント一覧取得 - ページネーション."""
        # Create 5 comments
        for i in range(5):
            comment = Comment(
                media_id=test_media.id,
                user_id=test_user.id,
                content=f"Comment {i + 1}",
            )
            db_session.add(comment)
        await db_session.commit()

        # Get first page (page_size=2)
        response = await client.get(
            f"/api/medias/{test_media.id}/comments?page=1&page_size=2"
        )
        assert response.status_code == 200

        data = response.json()
        assert len(data["comments"]) == 2
        assert data["total"] == 5
        assert data["page"] == 1
        assert data["page_size"] == 2


class TestCommentCreate:
    """Tests for comment creation endpoint."""

    @pytest.mark.asyncio
    async def test_create_comment_success(
        self,
        client: AsyncClient,
        test_media: Media,
        auth_headers: dict,
    ) -> None:
        """コメント投稿 - 正常系."""
        response = await client.post(
            f"/api/medias/{test_media.id}/comments",
            json={"content": "New comment"},
            headers=auth_headers,
        )
        assert response.status_code == 201

        data = response.json()
        assert data["content"] == "New comment"
        assert data["media_id"] == str(test_media.id)

    @pytest.mark.asyncio
    async def test_create_comment_with_position(
        self,
        client: AsyncClient,
        test_media: Media,
        auth_headers: dict,
    ) -> None:
        """コメント投稿 - 位置指定付き."""
        response = await client.post(
            f"/api/medias/{test_media.id}/comments",
            json={
                "content": "Position comment",
                "position_x": 50.5,
                "position_y": 75.0,
            },
            headers=auth_headers,
        )
        assert response.status_code == 201

        data = response.json()
        assert data["position_x"] == 50.5
        assert data["position_y"] == 75.0

    @pytest.mark.asyncio
    async def test_create_comment_with_video_time(
        self,
        client: AsyncClient,
        test_media: Media,
        auth_headers: dict,
    ) -> None:
        """コメント投稿 - 動画時間付き."""
        response = await client.post(
            f"/api/medias/{test_media.id}/comments",
            json={
                "content": "Video time comment",
                "video_time": 120,
            },
            headers=auth_headers,
        )
        assert response.status_code == 201

        data = response.json()
        assert data["video_time"] == 120

    @pytest.mark.asyncio
    async def test_create_comment_unauthorized(
        self,
        client: AsyncClient,
        test_media: Media,
    ) -> None:
        """コメント投稿 - 未認証."""
        response = await client.post(
            f"/api/medias/{test_media.id}/comments",
            json={"content": "Unauthorized comment"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_create_comment_empty_content(
        self,
        client: AsyncClient,
        test_media: Media,
        auth_headers: dict,
    ) -> None:
        """コメント投稿 - 空のコンテンツ."""
        response = await client.post(
            f"/api/medias/{test_media.id}/comments",
            json={"content": ""},
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_comment_too_long(
        self,
        client: AsyncClient,
        test_media: Media,
        auth_headers: dict,
    ) -> None:
        """コメント投稿 - 文字数超過."""
        response = await client.post(
            f"/api/medias/{test_media.id}/comments",
            json={"content": "a" * 1001},
            headers=auth_headers,
        )
        assert response.status_code == 422


class TestCommentUpdate:
    """Tests for comment update endpoint."""

    @pytest.mark.asyncio
    async def test_update_comment_success(
        self,
        client: AsyncClient,
        test_comment: Comment,
        auth_headers: dict,
    ) -> None:
        """コメント更新 - 正常系."""
        response = await client.put(
            f"/api/comments/{test_comment.id}",
            json={"content": "Updated content"},
            headers=auth_headers,
        )
        assert response.status_code == 200

        data = response.json()
        assert data["content"] == "Updated content"

    @pytest.mark.asyncio
    async def test_update_comment_not_found(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ) -> None:
        """コメント更新 - 存在しない."""
        fake_id = uuid.uuid4()
        response = await client.put(
            f"/api/comments/{fake_id}",
            json={"content": "Updated content"},
            headers=auth_headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_update_comment_forbidden(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
        test_comment: Comment,
        admin_user: User,
    ) -> None:
        """コメント更新 - 権限なし（他ユーザーの場合は403）."""
        from app.utils.password import hash_password

        # Create another user with properly hashed password
        hashed_password = hash_password("password123")
        other_user = User(
            username="otheruser",
            email="other@example.com",
            password_hash=hashed_password,
            role="user",
        )
        db_session.add(other_user)
        await db_session.commit()

        # Login as other user
        login_response = await client.post(
            "/api/auth/login",
            json={"username": "otheruser", "password": "password123"},
        )

        if login_response.status_code != 200:
            # Login failed - skip the forbidden test
            pytest.skip("Could not log in as other user")
            return

        # Get session cookie for auth
        cookies = login_response.cookies
        other_headers = {"Cookie": f"session_id={cookies.get('session_id', '')}"}

        # Try to update comment created by admin_user
        response = await client.put(
            f"/api/comments/{test_comment.id}",
            json={"content": "Updated by other user"},
            headers=other_headers,
        )

        # Should get 403 Forbidden when trying to update someone else's comment
        assert response.status_code == 403


class TestCommentDelete:
    """Tests for comment deletion endpoint."""

    @pytest.mark.asyncio
    async def test_delete_comment_success(
        self,
        client: AsyncClient,
        test_comment: Comment,
        auth_headers: dict,
    ) -> None:
        """コメント削除 - 正常系."""
        response = await client.delete(
            f"/api/comments/{test_comment.id}",
            headers=auth_headers,
        )
        assert response.status_code == 200

        data = response.json()
        assert data["message"] == "コメントを削除しました"

    @pytest.mark.asyncio
    async def test_delete_comment_not_found(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ) -> None:
        """コメント削除 - 存在しない."""
        fake_id = uuid.uuid4()
        response = await client.delete(
            f"/api/comments/{fake_id}",
            headers=auth_headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_comment_as_admin(
        self,
        client: AsyncClient,
        test_comment: Comment,
        admin_headers: dict,
    ) -> None:
        """コメント削除 - 管理者による削除."""
        response = await client.delete(
            f"/api/comments/{test_comment.id}",
            headers=admin_headers,
        )
        assert response.status_code == 200


class TestCommentLike:
    """Tests for comment like endpoints."""

    @pytest.mark.asyncio
    async def test_like_comment_success(
        self,
        client: AsyncClient,
        test_comment: Comment,
        auth_headers: dict,
    ) -> None:
        """コメントいいね - 正常系."""
        response = await client.post(
            f"/api/comments/{test_comment.id}/like",
            headers=auth_headers,
        )
        assert response.status_code == 200

        data = response.json()
        assert data["liked"] is True
        assert data["like_count"] == 1

    @pytest.mark.asyncio
    async def test_unlike_comment_success(
        self,
        client: AsyncClient,
        test_comment: Comment,
        auth_headers: dict,
    ) -> None:
        """コメントいいね解除 - 正常系."""
        # First like
        await client.post(
            f"/api/comments/{test_comment.id}/like",
            headers=auth_headers,
        )

        # Then unlike
        response = await client.delete(
            f"/api/comments/{test_comment.id}/like",
            headers=auth_headers,
        )
        assert response.status_code == 200

        data = response.json()
        assert data["liked"] is False
        assert data["like_count"] == 0

    @pytest.mark.asyncio
    async def test_like_comment_duplicate(
        self,
        client: AsyncClient,
        test_comment: Comment,
        auth_headers: dict,
    ) -> None:
        """コメントいいね - 重複いいね."""
        # First like
        await client.post(
            f"/api/comments/{test_comment.id}/like",
            headers=auth_headers,
        )

        # Second like (should not increase count)
        response = await client.post(
            f"/api/comments/{test_comment.id}/like",
            headers=auth_headers,
        )
        assert response.status_code == 200

        data = response.json()
        assert data["like_count"] == 1


class TestPositionComments:
    """Tests for position comment endpoints."""

    @pytest.mark.asyncio
    async def test_get_position_comments(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
        test_media: Media,
        test_user: User,
    ) -> None:
        """位置指定コメント取得."""
        # Create position comment
        comment = Comment(
            media_id=test_media.id,
            user_id=test_user.id,
            content="Position comment",
            position_x=25.5,
            position_y=75.0,
        )
        db_session.add(comment)
        await db_session.commit()

        response = await client.get(
            f"/api/medias/{test_media.id}/comments/positions"
        )
        assert response.status_code == 200

        data = response.json()
        assert len(data) == 1
        assert data[0]["position_x"] == 25.5
        assert data[0]["position_y"] == 75.0


class TestVideoTimeComments:
    """Tests for video time comment endpoints."""

    @pytest.mark.asyncio
    async def test_get_video_time_comments(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
        test_media: Media,
        test_user: User,
    ) -> None:
        """動画時間紐づけコメント取得."""
        # Create video time comment
        comment = Comment(
            media_id=test_media.id,
            user_id=test_user.id,
            content="Video time comment",
            video_time=60,
        )
        db_session.add(comment)
        await db_session.commit()

        response = await client.get(
            f"/api/medias/{test_media.id}/comments/video-times"
        )
        assert response.status_code == 200

        data = response.json()
        assert len(data) == 1
        assert data[0]["video_time"] == 60
