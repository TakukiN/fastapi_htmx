"""
Notification API Tests.

通知関連APIのテストケースを定義する。
"""

import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification
from app.models.user import User


@pytest_asyncio.fixture
async def test_notification(
    db_session: AsyncSession, test_user: User
) -> Notification:
    """Create a test notification."""
    notification = Notification(
        user_id=test_user.id,
        type="comment",
        title="テスト通知",
        message="これはテスト通知メッセージです。",
        is_read=False,
    )
    db_session.add(notification)
    await db_session.commit()
    await db_session.refresh(notification)
    return notification


@pytest_asyncio.fixture
async def multiple_notifications(
    db_session: AsyncSession, test_user: User
) -> list[Notification]:
    """Create multiple test notifications."""
    notifications = []
    types = ["new_post", "comment", "like", "system", "comment"]

    for i, ntype in enumerate(types):
        notification = Notification(
            user_id=test_user.id,
            type=ntype,
            title=f"通知 {i + 1}",
            message=f"メッセージ {i + 1}",
            is_read=(i % 2 == 0),  # 偶数は既読
        )
        db_session.add(notification)
        notifications.append(notification)

    await db_session.commit()
    for n in notifications:
        await db_session.refresh(n)

    return notifications


class TestNotificationList:
    """Tests for notification list endpoint."""

    @pytest.mark.asyncio
    async def test_get_notifications_empty(
        self, client: AsyncClient, auth_headers: dict
    ) -> None:
        """通知一覧取得 - 空の場合."""
        response = await client.get(
            "/api/notifications", headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        assert data["notifications"] == []
        assert data["total"] == 0
        assert data["unread_count"] == 0

    @pytest.mark.asyncio
    async def test_get_notifications_with_data(
        self,
        client: AsyncClient,
        multiple_notifications: list[Notification],
        auth_headers: dict,
    ) -> None:
        """通知一覧取得 - データあり."""
        response = await client.get(
            "/api/notifications", headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        assert len(data["notifications"]) == 5
        assert data["total"] == 5

    @pytest.mark.asyncio
    async def test_get_notifications_pagination(
        self,
        client: AsyncClient,
        multiple_notifications: list[Notification],
        auth_headers: dict,
    ) -> None:
        """通知一覧取得 - ページネーション."""
        response = await client.get(
            "/api/notifications?page=1&page_size=2", headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        assert len(data["notifications"]) == 2
        assert data["total"] == 5
        assert data["page"] == 1
        assert data["page_size"] == 2

    @pytest.mark.asyncio
    async def test_get_notifications_unread_only(
        self,
        client: AsyncClient,
        multiple_notifications: list[Notification],
        auth_headers: dict,
    ) -> None:
        """通知一覧取得 - 未読のみ."""
        response = await client.get(
            "/api/notifications?unread_only=true", headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        # Odd indexes are unread (1, 3) = 2
        assert data["total"] == 2
        for notification in data["notifications"]:
            assert notification["is_read"] is False

    @pytest.mark.asyncio
    async def test_get_notifications_by_type(
        self,
        client: AsyncClient,
        multiple_notifications: list[Notification],
        auth_headers: dict,
    ) -> None:
        """通知一覧取得 - 種別フィルタ."""
        response = await client.get(
            "/api/notifications?notification_type=comment", headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == 2
        for notification in data["notifications"]:
            assert notification["type"] == "comment"

    @pytest.mark.asyncio
    async def test_get_notifications_unauthorized(
        self, client: AsyncClient
    ) -> None:
        """通知一覧取得 - 未認証."""
        response = await client.get("/api/notifications")
        assert response.status_code == 401


class TestUnreadCount:
    """Tests for unread count endpoint."""

    @pytest.mark.asyncio
    async def test_get_unread_count_empty(
        self, client: AsyncClient, auth_headers: dict
    ) -> None:
        """未読数取得 - 空の場合."""
        response = await client.get(
            "/api/notifications/unread-count", headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        assert data["unread_count"] == 0

    @pytest.mark.asyncio
    async def test_get_unread_count_with_data(
        self,
        client: AsyncClient,
        multiple_notifications: list[Notification],
        auth_headers: dict,
    ) -> None:
        """未読数取得 - データあり."""
        response = await client.get(
            "/api/notifications/unread-count", headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        # Odd indexes are unread (1, 3) = 2
        assert data["unread_count"] == 2


class TestNotificationDetail:
    """Tests for notification detail endpoint."""

    @pytest.mark.asyncio
    async def test_get_notification(
        self,
        client: AsyncClient,
        test_notification: Notification,
        auth_headers: dict,
    ) -> None:
        """通知詳細取得 - 正常系."""
        response = await client.get(
            f"/api/notifications/{test_notification.id}", headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        assert data["title"] == "テスト通知"
        assert data["type"] == "comment"

    @pytest.mark.asyncio
    async def test_get_notification_not_found(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ) -> None:
        """通知詳細取得 - 存在しない."""
        fake_id = uuid.uuid4()
        response = await client.get(
            f"/api/notifications/{fake_id}", headers=auth_headers
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_notification_forbidden(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
        test_notification: Notification,
        admin_headers: dict,
    ) -> None:
        """通知詳細取得 - 他ユーザーの通知."""
        # admin_headers is for admin_user, not test_user
        # This should return 403 if the notification belongs to test_user
        response = await client.get(
            f"/api/notifications/{test_notification.id}", headers=admin_headers
        )
        assert response.status_code == 403


class TestMarkAsRead:
    """Tests for mark as read endpoint."""

    @pytest.mark.asyncio
    async def test_mark_as_read_success(
        self,
        client: AsyncClient,
        test_notification: Notification,
        auth_headers: dict,
    ) -> None:
        """既読更新 - 正常系."""
        response = await client.put(
            f"/api/notifications/{test_notification.id}/read",
            headers=auth_headers,
        )
        assert response.status_code == 200

        data = response.json()
        assert data["notification_id"] == str(test_notification.id)
        assert data["is_read"] is True

    @pytest.mark.asyncio
    async def test_mark_as_read_not_found(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ) -> None:
        """既読更新 - 存在しない."""
        fake_id = uuid.uuid4()
        response = await client.put(
            f"/api/notifications/{fake_id}/read", headers=auth_headers
        )
        assert response.status_code == 404


class TestMarkAllAsRead:
    """Tests for mark all as read endpoint."""

    @pytest.mark.asyncio
    async def test_mark_all_as_read_success(
        self,
        client: AsyncClient,
        multiple_notifications: list[Notification],
        auth_headers: dict,
    ) -> None:
        """全既読更新 - 正常系."""
        response = await client.put(
            "/api/notifications/read-all", headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        # 2 notifications were unread
        assert data["updated_count"] == 2

        # Verify all are now read
        response = await client.get(
            "/api/notifications/unread-count", headers=auth_headers
        )
        assert response.json()["unread_count"] == 0

    @pytest.mark.asyncio
    async def test_mark_all_as_read_empty(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ) -> None:
        """全既読更新 - 通知なし."""
        response = await client.put(
            "/api/notifications/read-all", headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        assert data["updated_count"] == 0
