"""
User Administration API Tests.

ユーザー管理（管理者機能）APIのテストケース。
"""

import pytest
from httpx import AsyncClient

from app.models.user import User


class TestUserList:
    """Tests for user list endpoint."""

    @pytest.mark.asyncio
    async def test_list_users_as_admin(
        self, client: AsyncClient, admin_headers: dict[str, str], test_user: User
    ) -> None:
        """正常系: 管理者がユーザー一覧取得"""
        response = await client.get(
            "/api/users/",
            headers=admin_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "users" in data
        assert "total" in data
        assert data["total"] >= 2  # admin_user + test_user

    @pytest.mark.asyncio
    async def test_list_users_with_pagination(
        self, client: AsyncClient, admin_headers: dict[str, str]
    ) -> None:
        """正常系: ページネーション"""
        response = await client.get(
            "/api/users/?page=1&page_size=10",
            headers=admin_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 1
        assert data["page_size"] == 10

    @pytest.mark.asyncio
    async def test_list_users_as_normal_user(
        self, client: AsyncClient, auth_headers: dict[str, str]
    ) -> None:
        """異常系: 一般ユーザーはアクセス不可"""
        response = await client.get(
            "/api/users/",
            headers=auth_headers,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_list_users_not_authenticated(self, client: AsyncClient) -> None:
        """異常系: 未認証"""
        response = await client.get("/api/users/")
        assert response.status_code == 401


class TestGetUser:
    """Tests for get user endpoint."""

    @pytest.mark.asyncio
    async def test_get_user_as_admin(
        self, client: AsyncClient, admin_headers: dict[str, str], test_user: User
    ) -> None:
        """正常系: 管理者がユーザー詳細取得"""
        response = await client.get(
            f"/api/users/{test_user.id}",
            headers=admin_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "testuser"

    @pytest.mark.asyncio
    async def test_get_nonexistent_user(
        self, client: AsyncClient, admin_headers: dict[str, str]
    ) -> None:
        """異常系: 存在しないユーザー"""
        response = await client.get(
            "/api/users/00000000-0000-0000-0000-000000000000",
            headers=admin_headers,
        )
        assert response.status_code == 404


class TestRoleChange:
    """Tests for role change endpoint."""

    @pytest.mark.asyncio
    async def test_change_role_to_admin(
        self, client: AsyncClient, admin_headers: dict[str, str], test_user: User
    ) -> None:
        """正常系: 一般ユーザーを管理者に変更"""
        response = await client.put(
            f"/api/users/{test_user.id}/role",
            headers=admin_headers,
            json={"role": "admin"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "admin"

    @pytest.mark.asyncio
    async def test_change_role_to_user(
        self, client: AsyncClient, admin_headers: dict[str, str], test_user: User
    ) -> None:
        """正常系: 権限を一般ユーザーに変更"""
        response = await client.put(
            f"/api/users/{test_user.id}/role",
            headers=admin_headers,
            json={"role": "user"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "user"

    @pytest.mark.asyncio
    async def test_change_own_role(
        self, client: AsyncClient, admin_headers: dict[str, str], admin_user: User
    ) -> None:
        """異常系: 自分自身の権限変更は不可"""
        response = await client.put(
            f"/api/users/{admin_user.id}/role",
            headers=admin_headers,
            json={"role": "user"},
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_change_role_invalid(
        self, client: AsyncClient, admin_headers: dict[str, str], test_user: User
    ) -> None:
        """異常系: 無効な権限値"""
        response = await client.put(
            f"/api/users/{test_user.id}/role",
            headers=admin_headers,
            json={"role": "invalid_role"},
        )
        assert response.status_code == 422  # Pydantic validation error

    @pytest.mark.asyncio
    async def test_change_role_as_normal_user(
        self, client: AsyncClient, auth_headers: dict[str, str], admin_user: User
    ) -> None:
        """異常系: 一般ユーザーは権限変更不可"""
        response = await client.put(
            f"/api/users/{admin_user.id}/role",
            headers=auth_headers,
            json={"role": "user"},
        )
        assert response.status_code == 403


class TestUserDelete:
    """Tests for user delete endpoint."""

    @pytest.mark.asyncio
    async def test_delete_user_success(
        self, client: AsyncClient, admin_headers: dict[str, str], test_user: User
    ) -> None:
        """正常系: ユーザー削除成功"""
        response = await client.delete(
            f"/api/users/{test_user.id}",
            headers=admin_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "ユーザーを削除しました"

        # 削除されたユーザーは取得できない
        get_response = await client.get(
            f"/api/users/{test_user.id}",
            headers=admin_headers,
        )
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_self(
        self, client: AsyncClient, admin_headers: dict[str, str], admin_user: User
    ) -> None:
        """異常系: 自分自身の削除は不可"""
        response = await client.delete(
            f"/api/users/{admin_user.id}",
            headers=admin_headers,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_delete_nonexistent_user(
        self, client: AsyncClient, admin_headers: dict[str, str]
    ) -> None:
        """異常系: 存在しないユーザー削除"""
        response = await client.delete(
            "/api/users/00000000-0000-0000-0000-000000000000",
            headers=admin_headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_as_normal_user(
        self, client: AsyncClient, auth_headers: dict[str, str], admin_user: User
    ) -> None:
        """異常系: 一般ユーザーは削除不可"""
        response = await client.delete(
            f"/api/users/{admin_user.id}",
            headers=auth_headers,
        )
        assert response.status_code == 403
