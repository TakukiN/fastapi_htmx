"""
Authentication API Tests.

認証関連APIのテストケース。
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class TestUserRegistration:
    """Tests for user registration endpoint."""

    @pytest.mark.asyncio
    async def test_register_success(self, client: AsyncClient) -> None:
        """正常系: ユーザー登録成功"""
        response = await client.post(
            "/api/auth/register",
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "password": "NewPass123",
                "password_confirm": "NewPass123",
                "display_name": "New User",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == "newuser"
        assert data["email"] == "newuser@example.com"
        assert data["display_name"] == "New User"
        assert data["role"] == "user"
        assert "password" not in data
        assert "password_hash" not in data

    @pytest.mark.asyncio
    async def test_register_password_mismatch(self, client: AsyncClient) -> None:
        """異常系: パスワード確認不一致"""
        response = await client.post(
            "/api/auth/register",
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "password": "NewPass123",
                "password_confirm": "DifferentPass123",
            },
        )
        assert response.status_code == 400
        data = response.json()
        assert data["error"]["code"] == "USER_004"

    @pytest.mark.asyncio
    async def test_register_weak_password(self, client: AsyncClient) -> None:
        """異常系: パスワードが弱い"""
        response = await client.post(
            "/api/auth/register",
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "password": "weak",
                "password_confirm": "weak",
            },
        )
        assert response.status_code == 422
        data = response.json()
        # Pydantic validation error format
        assert "detail" in data or "error" in data

    @pytest.mark.asyncio
    async def test_register_duplicate_username(
        self, client: AsyncClient, test_user: User
    ) -> None:
        """異常系: ユーザー名重複"""
        response = await client.post(
            "/api/auth/register",
            json={
                "username": test_user.username,  # 既存のユーザー名
                "email": "another_unique@example.com",
                "password": "NewPass123",
                "password_confirm": "NewPass123",
            },
        )
        assert response.status_code == 409
        data = response.json()
        assert data["error"]["code"] == "USER_002"

    @pytest.mark.asyncio
    async def test_register_duplicate_email(
        self, client: AsyncClient, test_user: User
    ) -> None:
        """異常系: メールアドレス重複"""
        response = await client.post(
            "/api/auth/register",
            json={
                "username": "anotheruser_unique",
                "email": test_user.email,  # 既存のメールアドレス
                "password": "NewPass123",
                "password_confirm": "NewPass123",
            },
        )
        assert response.status_code == 409
        data = response.json()
        assert data["error"]["code"] == "USER_002"


class TestLogin:
    """Tests for login endpoint."""

    @pytest.mark.asyncio
    async def test_login_with_username_success(
        self, client: AsyncClient, test_user: User
    ) -> None:
        """正常系: ユーザー名でログイン成功"""
        response = await client.post(
            "/api/auth/login",
            json={"username": test_user.username, "password": "Test1234"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "ログインしました"
        assert data["user"]["username"] == test_user.username
        assert "session_id" in response.cookies

    @pytest.mark.asyncio
    async def test_login_with_email_success(
        self, client: AsyncClient, test_user: User
    ) -> None:
        """正常系: メールアドレスでログイン成功"""
        response = await client.post(
            "/api/auth/login",
            json={"username": test_user.email, "password": "Test1234"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["user"]["email"] == test_user.email

    @pytest.mark.asyncio
    async def test_login_wrong_password(
        self, client: AsyncClient, test_user: User
    ) -> None:
        """異常系: パスワード間違い"""
        response = await client.post(
            "/api/auth/login",
            json={"username": test_user.username, "password": "WrongPass123"},
        )
        assert response.status_code == 401
        data = response.json()
        assert data["error"]["code"] == "AUTH_001"

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client: AsyncClient) -> None:
        """異常系: 存在しないユーザー"""
        response = await client.post(
            "/api/auth/login",
            json={"username": "nonexistent", "password": "Test1234"},
        )
        assert response.status_code == 401


class TestLogout:
    """Tests for logout endpoint."""

    @pytest.mark.asyncio
    async def test_logout_success(
        self, client: AsyncClient, auth_headers: dict[str, str]
    ) -> None:
        """正常系: ログアウト成功"""
        response = await client.post(
            "/api/auth/logout",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "ログアウトしました"

    @pytest.mark.asyncio
    async def test_logout_not_authenticated(self, client: AsyncClient) -> None:
        """異常系: 未認証でログアウト"""
        response = await client.post("/api/auth/logout")
        assert response.status_code == 401


class TestGetCurrentUser:
    """Tests for get current user endpoint."""

    @pytest.mark.asyncio
    async def test_get_me_success(
        self, client: AsyncClient, auth_headers: dict[str, str], test_user: User
    ) -> None:
        """正常系: 現在のユーザー情報取得"""
        response = await client.get(
            "/api/auth/me",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == test_user.username
        assert data["email"] == test_user.email

    @pytest.mark.asyncio
    async def test_get_me_not_authenticated(self, client: AsyncClient) -> None:
        """異常系: 未認証"""
        response = await client.get("/api/auth/me")
        assert response.status_code == 401


class TestPasswordChange:
    """Tests for password change endpoint."""

    @pytest.mark.asyncio
    async def test_change_password_success(
        self, client: AsyncClient, auth_headers: dict[str, str]
    ) -> None:
        """正常系: パスワード変更成功"""
        response = await client.put(
            "/api/auth/password",
            headers=auth_headers,
            json={
                "current_password": "Test1234",
                "new_password": "NewTest5678",
                "new_password_confirm": "NewTest5678",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "パスワードを変更しました"

    @pytest.mark.asyncio
    async def test_change_password_wrong_current(
        self, client: AsyncClient, auth_headers: dict[str, str]
    ) -> None:
        """異常系: 現在のパスワードが間違い"""
        response = await client.put(
            "/api/auth/password",
            headers=auth_headers,
            json={
                "current_password": "WrongPassword",
                "new_password": "NewTest5678",
                "new_password_confirm": "NewTest5678",
            },
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_change_password_mismatch(
        self, client: AsyncClient, auth_headers: dict[str, str]
    ) -> None:
        """異常系: 新しいパスワード確認不一致"""
        response = await client.put(
            "/api/auth/password",
            headers=auth_headers,
            json={
                "current_password": "Test1234",
                "new_password": "NewTest5678",
                "new_password_confirm": "DifferentPass",
            },
        )
        assert response.status_code == 400


class TestProfileUpdate:
    """Tests for profile update endpoint."""

    @pytest.mark.asyncio
    async def test_update_profile_success(
        self, client: AsyncClient, auth_headers: dict[str, str]
    ) -> None:
        """正常系: プロフィール更新成功"""
        response = await client.put(
            "/api/auth/profile",
            headers=auth_headers,
            json={
                "display_name": "Updated Name",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["display_name"] == "Updated Name"

    @pytest.mark.asyncio
    async def test_update_email_success(
        self, client: AsyncClient, auth_headers: dict[str, str]
    ) -> None:
        """正常系: メールアドレス更新成功"""
        response = await client.put(
            "/api/auth/profile",
            headers=auth_headers,
            json={
                "email": "newemail@example.com",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "newemail@example.com"
