"""
Admin Router.

運営管理関連のAPIエンドポイントを定義する。
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user
from app.middleware.csrf import validate_csrf_token
from app.models.user import User
from app.services.admin_service import AdminService

router = APIRouter()


# スキーマ定義

class UserResponse(BaseModel):
    """ユーザーレスポンス."""

    id: str
    username: str
    email: Optional[str] = None
    display_name: Optional[str] = None
    role: str
    is_active: bool
    created_at: str


class UserListResponse(BaseModel):
    """ユーザー一覧レスポンス."""

    users: list[UserResponse]
    total: int


class UserDetailResponse(BaseModel):
    """ユーザー詳細レスポンス."""

    user: UserResponse
    stats: dict


class UpdateRoleRequest(BaseModel):
    """ロール更新リクエスト."""

    role: str = Field(..., description="新しいロール（user, moderator, admin）")


class UpdateStatusRequest(BaseModel):
    """ステータス更新リクエスト."""

    is_active: bool = Field(..., description="アクティブ状態")


class BanUserRequest(BaseModel):
    """ユーザーBANリクエスト."""

    reason: Optional[str] = Field(None, max_length=500, description="BAN理由")


class DeleteContentRequest(BaseModel):
    """コンテンツ削除リクエスト."""

    reason: Optional[str] = Field(None, max_length=500, description="削除理由")


class SystemNotificationRequest(BaseModel):
    """システム通知リクエスト."""

    title: str = Field(..., min_length=1, max_length=100, description="タイトル")
    message: str = Field(..., min_length=1, max_length=1000, description="メッセージ")
    target_users: Optional[list[str]] = Field(None, description="対象ユーザーID")
    target_role: Optional[str] = Field(None, description="対象ロール")


class SystemStatsResponse(BaseModel):
    """システム統計レスポンス."""

    users: dict
    medias: dict
    comments: dict


class BulkActionRequest(BaseModel):
    """一括操作リクエスト."""

    user_ids: list[str] = Field(..., min_items=1, description="対象ユーザーID")
    reason: Optional[str] = Field(None, max_length=500, description="理由")


def _convert_user(user: User) -> UserResponse:
    """ユーザーをレスポンス形式に変換."""
    return UserResponse(
        id=str(user.id),
        username=user.username,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at.isoformat(),
    )


def _require_admin(current_user: User):
    """管理者権限チェック."""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="管理者権限が必要です")


# ユーザー管理

@router.get("/admin/users", response_model=UserListResponse)
async def get_users(
    role: Optional[str] = Query(None, description="ロールフィルタ"),
    is_active: Optional[bool] = Query(None, description="アクティブフィルタ"),
    search: Optional[str] = Query(None, description="検索キーワード"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserListResponse:
    """
    ユーザー一覧取得API（管理者）.

    Args:
        role: ロールフィルタ
        is_active: アクティブフィルタ
        search: 検索キーワード
        limit: 取得件数
        offset: オフセット
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        ユーザー一覧
    """
    _require_admin(current_user)
    admin_service = AdminService(db)

    users, total = await admin_service.get_users(
        role=role,
        is_active=is_active,
        search=search,
        limit=limit,
        offset=offset,
    )

    return UserListResponse(
        users=[_convert_user(u) for u in users],
        total=total,
    )


@router.get("/admin/users/{user_id}", response_model=UserDetailResponse)
async def get_user_detail(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserDetailResponse:
    """
    ユーザー詳細取得API（管理者）.

    Args:
        user_id: ユーザーID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        ユーザー詳細
    """
    _require_admin(current_user)
    admin_service = AdminService(db)

    result = await admin_service.get_user_detail(user_id)
    if not result:
        raise HTTPException(status_code=404, detail="ユーザーが見つかりません")

    return UserDetailResponse(
        user=_convert_user(result["user"]),
        stats=result["stats"],
    )


@router.put("/admin/users/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: UUID,
    data: UpdateRoleRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> UserResponse:
    """
    ユーザーロール更新API（管理者）.

    Args:
        user_id: ユーザーID
        data: 更新データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        更新されたユーザー
    """
    _require_admin(current_user)
    admin_service = AdminService(db)

    try:
        user = await admin_service.update_user_role(user_id, data.role)
        if not user:
            raise HTTPException(status_code=404, detail="ユーザーが見つかりません")
        return _convert_user(user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/admin/users/{user_id}/status", response_model=UserResponse)
async def update_user_status(
    user_id: UUID,
    data: UpdateStatusRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> UserResponse:
    """
    ユーザーステータス更新API（管理者）.

    Args:
        user_id: ユーザーID
        data: 更新データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        更新されたユーザー
    """
    _require_admin(current_user)
    admin_service = AdminService(db)

    user = await admin_service.update_user_status(user_id, data.is_active)
    if not user:
        raise HTTPException(status_code=404, detail="ユーザーが見つかりません")

    return _convert_user(user)


@router.post("/admin/users/{user_id}/ban", response_model=UserResponse)
async def ban_user(
    user_id: UUID,
    data: BanUserRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> UserResponse:
    """
    ユーザーBAN API（管理者）.

    Args:
        user_id: ユーザーID
        data: BANデータ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        BANされたユーザー
    """
    _require_admin(current_user)
    admin_service = AdminService(db)

    user = await admin_service.ban_user(
        user_id=user_id,
        reason=data.reason,
        banned_by=current_user.id,
    )
    if not user:
        raise HTTPException(status_code=404, detail="ユーザーが見つかりません")

    return _convert_user(user)


# コンテンツ管理

@router.delete("/admin/medias/{media_id}")
async def delete_media(
    media_id: UUID,
    data: Optional[DeleteContentRequest] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
):
    """
    メディア削除API（管理者）.

    Args:
        media_id: メディアID
        data: 削除データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        削除結果
    """
    _require_admin(current_user)
    admin_service = AdminService(db)

    success = await admin_service.delete_media(
        media_id=media_id,
        reason=data.reason if data else None,
        deleted_by=current_user.id,
    )
    if not success:
        raise HTTPException(status_code=404, detail="メディアが見つかりません")

    return {"message": "メディアを削除しました"}


@router.delete("/admin/comments/{comment_id}")
async def delete_comment(
    comment_id: UUID,
    data: Optional[DeleteContentRequest] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
):
    """
    コメント削除API（管理者）.

    Args:
        comment_id: コメントID
        data: 削除データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        削除結果
    """
    _require_admin(current_user)
    admin_service = AdminService(db)

    success = await admin_service.delete_comment(
        comment_id=comment_id,
        reason=data.reason if data else None,
        deleted_by=current_user.id,
    )
    if not success:
        raise HTTPException(status_code=404, detail="コメントが見つかりません")

    return {"message": "コメントを削除しました"}


# システム管理

@router.get("/admin/stats", response_model=SystemStatsResponse)
async def get_system_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SystemStatsResponse:
    """
    システム統計取得API（管理者）.

    Args:
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        システム統計
    """
    _require_admin(current_user)
    admin_service = AdminService(db)

    stats = await admin_service.get_system_stats()
    return SystemStatsResponse(**stats)


@router.get("/admin/stats/users")
async def get_user_count(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """ユーザー数を取得（管理画面用）."""
    _require_admin(current_user)
    admin_service = AdminService(db)
    stats = await admin_service.get_system_stats()
    return stats["users"].get("total", 0)


@router.get("/admin/stats/media")
async def get_media_count(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """メディア数を取得（管理画面用）."""
    _require_admin(current_user)
    admin_service = AdminService(db)
    stats = await admin_service.get_system_stats()
    return stats["medias"].get("total", 0)


@router.get("/admin/stats/tags")
async def get_tag_count(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """タグ数を取得（管理画面用）."""
    _require_admin(current_user)
    admin_service = AdminService(db)
    stats = await admin_service.get_system_stats()
    return stats.get("tags", {}).get("total", 0)


@router.get("/admin/stats/comments")
async def get_comment_count(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """コメント数を取得（管理画面用）."""
    _require_admin(current_user)
    admin_service = AdminService(db)
    stats = await admin_service.get_system_stats()
    return stats["comments"].get("total", 0)


@router.post("/admin/notifications/send")
async def send_system_notification(
    data: SystemNotificationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
):
    """
    システム通知送信API（管理者）.

    Args:
        data: 通知データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        送信結果
    """
    _require_admin(current_user)
    admin_service = AdminService(db)

    target_users = None
    if data.target_users:
        target_users = [UUID(uid) for uid in data.target_users]

    count = await admin_service.send_system_notification(
        title=data.title,
        message=data.message,
        target_users=target_users,
        target_role=data.target_role,
    )

    return {"message": f"{count}件の通知を送信しました", "count": count}


# 一括操作

@router.post("/admin/users/bulk-ban")
async def bulk_ban_users(
    data: BulkActionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
):
    """
    ユーザー一括BAN API（管理者）.

    Args:
        data: 一括操作データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        BAN結果
    """
    _require_admin(current_user)
    admin_service = AdminService(db)

    user_ids = [UUID(uid) for uid in data.user_ids]
    count = await admin_service.bulk_ban_users(
        user_ids=user_ids,
        reason=data.reason,
        banned_by=current_user.id,
    )

    return {"message": f"{count}人のユーザーをBANしました", "count": count}


@router.delete("/admin/users/bulk")
async def bulk_delete_users(
    data: BulkActionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
):
    """
    ユーザー一括削除API（管理者）.

    Args:
        data: 一括操作データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        削除結果
    """
    _require_admin(current_user)
    admin_service = AdminService(db)

    user_ids = [UUID(uid) for uid in data.user_ids]
    count = await admin_service.bulk_delete_users(
        user_ids=user_ids,
        deleted_by=current_user.id,
    )

    return {"message": f"{count}人のユーザーを削除しました", "count": count}
