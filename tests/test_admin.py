"""
Admin機能のテスト.

運営管理機能のテストケース。
"""

import pytest
from datetime import date
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

from app.services.admin_service import AdminService


class TestAdminService:
    """運営管理サービスのテスト."""

    @pytest.fixture
    def mock_db(self):
        """モックDBセッション."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.add = MagicMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        db.delete = AsyncMock()
        return db

    @pytest.fixture
    def admin_service(self, mock_db):
        """運営管理サービスインスタンス."""
        return AdminService(mock_db)

    @pytest.mark.asyncio
    async def test_get_users(self, admin_service, mock_db):
        """ユーザー一覧取得."""
        mock_users = [MagicMock(), MagicMock()]
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 2
        mock_users_result = MagicMock()
        mock_users_result.scalars.return_value.all.return_value = mock_users

        mock_db.execute.side_effect = [mock_count_result, mock_users_result]

        users, total = await admin_service.get_users()

        assert total == 2
        assert len(users) == 2

    @pytest.mark.asyncio
    async def test_get_users_with_filters(self, admin_service, mock_db):
        """フィルタ付きユーザー一覧取得."""
        mock_users = [MagicMock()]
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1
        mock_users_result = MagicMock()
        mock_users_result.scalars.return_value.all.return_value = mock_users

        mock_db.execute.side_effect = [mock_count_result, mock_users_result]

        users, total = await admin_service.get_users(
            role="admin",
            is_active=True,
            search="test",
        )

        assert total == 1
        assert len(users) == 1

    @pytest.mark.asyncio
    async def test_get_user_detail(self, admin_service, mock_db):
        """ユーザー詳細取得."""
        user_id = uuid4()
        mock_user = MagicMock()
        mock_user.id = user_id

        mock_user_result = MagicMock()
        mock_user_result.scalars.return_value.first.return_value = mock_user

        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 10

        mock_db.execute.side_effect = [
            mock_user_result,  # user query
            mock_count_result,  # media count
            mock_count_result,  # comment count
        ]

        result = await admin_service.get_user_detail(user_id)

        assert result is not None
        assert result["user"] == mock_user
        assert "stats" in result

    @pytest.mark.asyncio
    async def test_get_user_detail_not_found(self, admin_service, mock_db):
        """存在しないユーザーの詳細取得."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.first.return_value = None
        mock_db.execute.return_value = mock_result

        result = await admin_service.get_user_detail(uuid4())

        assert result is None

    @pytest.mark.asyncio
    async def test_update_user_role_success(self, admin_service, mock_db):
        """ユーザーロール更新成功."""
        user_id = uuid4()
        mock_user = MagicMock()
        mock_user.role = "user"

        mock_result = MagicMock()
        mock_result.scalars.return_value.first.return_value = mock_user
        mock_db.execute.return_value = mock_result

        result = await admin_service.update_user_role(user_id, "admin")

        assert result == mock_user
        assert mock_user.role == "admin"
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_user_role_invalid(self, admin_service, mock_db):
        """無効なロールでの更新はエラー."""
        with pytest.raises(ValueError) as excinfo:
            await admin_service.update_user_role(uuid4(), "invalid_role")
        assert "無効なロール" in str(excinfo.value)

    @pytest.mark.asyncio
    async def test_update_user_status(self, admin_service, mock_db):
        """ユーザーステータス更新."""
        user_id = uuid4()
        mock_user = MagicMock()
        mock_user.is_active = True

        mock_result = MagicMock()
        mock_result.scalars.return_value.first.return_value = mock_user
        mock_db.execute.return_value = mock_result

        result = await admin_service.update_user_status(user_id, False)

        assert result == mock_user
        assert mock_user.is_active is False

    @pytest.mark.asyncio
    async def test_ban_user(self, admin_service, mock_db):
        """ユーザーBAN."""
        user_id = uuid4()
        mock_user = MagicMock()
        mock_user.is_active = True

        mock_result = MagicMock()
        mock_result.scalars.return_value.first.return_value = mock_user
        mock_db.execute.return_value = mock_result

        result = await admin_service.ban_user(user_id, reason="違反行為")

        assert result == mock_user
        assert mock_user.is_active is False

    @pytest.mark.asyncio
    async def test_delete_media(self, admin_service, mock_db):
        """メディア削除."""
        media_id = uuid4()
        mock_media = MagicMock()
        mock_media.id = media_id
        mock_media.user_id = uuid4()
        mock_media.title = "テスト投稿"

        mock_result = MagicMock()
        mock_result.scalars.return_value.first.return_value = mock_media
        mock_db.execute.return_value = mock_result

        result = await admin_service.delete_media(media_id, reason="違反コンテンツ")

        assert result is True
        mock_db.delete.assert_called_once_with(mock_media)
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_delete_media_not_found(self, admin_service, mock_db):
        """存在しないメディアの削除."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.first.return_value = None
        mock_db.execute.return_value = mock_result

        result = await admin_service.delete_media(uuid4())

        assert result is False

    @pytest.mark.asyncio
    async def test_delete_comment(self, admin_service, mock_db):
        """コメント削除."""
        comment_id = uuid4()
        mock_comment = MagicMock()
        mock_comment.id = comment_id
        mock_comment.user_id = uuid4()

        mock_result = MagicMock()
        mock_result.scalars.return_value.first.return_value = mock_comment
        mock_db.execute.return_value = mock_result

        result = await admin_service.delete_comment(comment_id)

        assert result is True
        mock_db.delete.assert_called_once_with(mock_comment)

    @pytest.mark.asyncio
    async def test_get_system_stats(self, admin_service, mock_db):
        """システム統計取得."""
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 100

        mock_db.execute.return_value = mock_count_result

        result = await admin_service.get_system_stats()

        assert "users" in result
        assert "medias" in result
        assert "comments" in result

    @pytest.mark.asyncio
    async def test_send_system_notification(self, admin_service, mock_db):
        """システム通知送信."""
        mock_users = [MagicMock(id=uuid4()), MagicMock(id=uuid4())]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_users
        mock_db.execute.return_value = mock_result

        count = await admin_service.send_system_notification(
            title="テスト通知",
            message="テストメッセージ",
        )

        assert count == 2
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_system_notification_to_role(self, admin_service, mock_db):
        """特定ロールへのシステム通知送信."""
        mock_users = [MagicMock(id=uuid4())]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_users
        mock_db.execute.return_value = mock_result

        count = await admin_service.send_system_notification(
            title="管理者向け通知",
            message="管理者メッセージ",
            target_role="admin",
        )

        assert count == 1

    @pytest.mark.asyncio
    async def test_bulk_ban_users(self, admin_service, mock_db):
        """ユーザー一括BAN."""
        user_ids = [uuid4(), uuid4(), uuid4()]

        mock_result = MagicMock()
        mock_result.rowcount = 3
        mock_db.execute.return_value = mock_result

        count = await admin_service.bulk_ban_users(user_ids)

        assert count == 3
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_bulk_delete_users(self, admin_service, mock_db):
        """ユーザー一括削除."""
        user_ids = [uuid4(), uuid4()]

        mock_result = MagicMock()
        mock_result.rowcount = 2
        mock_db.execute.return_value = mock_result

        count = await admin_service.bulk_delete_users(user_ids)

        assert count == 2


class TestAdminRouter:
    """運営管理ルーターの統合テスト."""

    @pytest.fixture
    def client(self):
        """テストクライアント."""
        from fastapi.testclient import TestClient
        from app.main import app
        return TestClient(app)

    def test_admin_users_requires_auth(self, client):
        """ユーザー一覧は認証が必要."""
        response = client.get("/api/admin/users")
        assert response.status_code in [401, 403, 422]

    def test_admin_stats_requires_auth(self, client):
        """システム統計は認証が必要."""
        response = client.get("/api/admin/stats")
        assert response.status_code in [401, 403, 422]
