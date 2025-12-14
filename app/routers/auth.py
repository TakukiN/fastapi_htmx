"""
Authentication Router.

認証関連のAPIエンドポイントを定義する。
"""

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import SESSION_COOKIE_NAME, get_current_user, get_session_id
from app.middleware.csrf import get_new_csrf_token, validate_csrf_token
from app.middleware.session import SessionManager, get_session_manager
from app.models.user import User
from app.schemas.user import (
    LoginRequest,
    LoginResponse,
    MessageResponse,
    PasswordChangeRequest,
    UserCreate,
    UserResponse,
    UserUpdate,
)
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """
    ユーザー登録API.

    新規ユーザーを登録する。

    Args:
        data: ユーザー登録データ
        db: データベースセッション

    Returns:
        作成されたユーザー情報

    Raises:
        ValidationError: パスワードが要件を満たさない場合
        UserAlreadyExistsError: ユーザー名またはメールアドレスが既に存在する場合
    """
    auth_service = AuthService(db)
    user = await auth_service.register(data)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=LoginResponse)
async def login(
    data: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
    session_manager: SessionManager = Depends(get_session_manager),
) -> LoginResponse:
    """
    ログインAPI.

    ユーザー認証を行い、セッションを作成する。

    Args:
        data: ログインデータ
        response: FastAPI Response
        db: データベースセッション
        session_manager: セッションマネージャー

    Returns:
        ログイン成功メッセージとユーザー情報

    Raises:
        AuthenticationError: 認証に失敗した場合
    """
    auth_service = AuthService(db)
    user = await auth_service.authenticate(data.username, data.password)

    # Create session
    session_id = await session_manager.create_session(user.id)

    # Set session cookie
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_id,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=86400,  # 24 hours
    )

    return LoginResponse(
        message="ログインしました",
        user=UserResponse.model_validate(user),
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    response: Response,
    session_id: str = Depends(get_session_id),
    session_manager: SessionManager = Depends(get_session_manager),
    _: User = Depends(get_current_user),
    __: bool = Depends(validate_csrf_token),
) -> MessageResponse:
    """
    ログアウトAPI.

    セッションを削除してログアウトする。

    Args:
        response: FastAPI Response
        session_id: セッションID
        session_manager: セッションマネージャー

    Returns:
        ログアウト成功メッセージ
    """
    if session_id:
        await session_manager.delete_session(session_id)

    # Delete session cookie
    response.delete_cookie(key=SESSION_COOKIE_NAME)

    return MessageResponse(message="ログアウトしました")


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """
    現在ユーザー取得API.

    ログイン中のユーザー情報を取得する。

    Args:
        current_user: 現在のユーザー

    Returns:
        ユーザー情報
    """
    return UserResponse.model_validate(current_user)


@router.put("/password", response_model=MessageResponse)
async def change_password(
    data: PasswordChangeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> MessageResponse:
    """
    パスワード変更API.

    ログイン中のユーザーのパスワードを変更する。

    Args:
        data: パスワード変更データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        パスワード変更成功メッセージ

    Raises:
        AuthenticationError: 現在のパスワードが正しくない場合
        PasswordMismatchError: 新しいパスワードと確認が一致しない場合
        ValidationError: 新しいパスワードが要件を満たさない場合
    """
    auth_service = AuthService(db)
    await auth_service.change_password(current_user.id, data)

    return MessageResponse(message="パスワードを変更しました")


@router.put("/profile", response_model=UserResponse)
async def update_profile(
    data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> UserResponse:
    """
    プロフィール更新API.

    ログイン中のユーザーのプロフィールを更新する。

    Args:
        data: プロフィール更新データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        更新後のユーザー情報

    Raises:
        UserAlreadyExistsError: メールアドレスが既に使用されている場合
    """
    auth_service = AuthService(db)
    user = await auth_service.update_profile(current_user.id, data)

    return UserResponse.model_validate(user)


@router.get("/csrf-token")
async def get_csrf_token(
    csrf_token: str = Depends(get_new_csrf_token),
    _: User = Depends(get_current_user),
) -> dict[str, str]:
    """
    CSRFトークン取得API.

    現在のセッションのCSRFトークンを取得する。

    Args:
        csrf_token: セッションのCSRFトークン

    Returns:
        CSRFトークン
    """
    return {"csrf_token": csrf_token or ""}
