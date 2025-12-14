"""
Application Exception Definitions.

アプリケーション全体で使用するカスタム例外クラスを定義する。
"""

from typing import Any, List, Optional

from app.constants import ErrorCode


class AppException(Exception):
    """
    Base exception class for application errors.

    Attributes:
        code: Error code string.
        message: Human-readable error message.
        status_code: HTTP status code.
        details: Additional error details.
    """

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: Optional[List[Any]] = None,
    ) -> None:
        """
        Initialize application exception.

        Args:
            code: Error code string.
            message: Human-readable error message.
            status_code: HTTP status code. Defaults to 400.
            details: Additional error details. Defaults to None.
        """
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or []
        super().__init__(self.message)


# Authentication Exceptions
class AuthenticationError(AppException):
    """Exception raised for authentication failures."""

    def __init__(self, message: str = "認証に失敗しました") -> None:
        """
        Initialize authentication error.

        Args:
            message: Error message. Defaults to "認証に失敗しました".
        """
        super().__init__(
            code=ErrorCode.INVALID_CREDENTIALS,
            message=message,
            status_code=401,
        )


class UnauthorizedError(AppException):
    """Exception raised when user is not authenticated."""

    def __init__(self, message: str = "ログインが必要です") -> None:
        """
        Initialize unauthorized error.

        Args:
            message: Error message. Defaults to "ログインが必要です".
        """
        super().__init__(
            code=ErrorCode.UNAUTHORIZED,
            message=message,
            status_code=401,
        )


class ForbiddenError(AppException):
    """Exception raised when user doesn't have permission."""

    def __init__(self, message: str = "この操作を行う権限がありません") -> None:
        """
        Initialize forbidden error.

        Args:
            message: Error message. Defaults to "この操作を行う権限がありません".
        """
        super().__init__(
            code=ErrorCode.FORBIDDEN,
            message=message,
            status_code=403,
        )


class SessionExpiredError(AppException):
    """Exception raised when session has expired."""

    def __init__(self, message: str = "セッションが期限切れです。再度ログインしてください") -> None:
        """
        Initialize session expired error.

        Args:
            message: Error message.
        """
        super().__init__(
            code=ErrorCode.SESSION_EXPIRED,
            message=message,
            status_code=401,
        )


class CSRFError(AppException):
    """Exception raised for CSRF validation failures."""

    def __init__(self, message: str = "不正なリクエストです") -> None:
        """
        Initialize CSRF error.

        Args:
            message: Error message. Defaults to "不正なリクエストです".
        """
        super().__init__(
            code=ErrorCode.CSRF_INVALID,
            message=message,
            status_code=403,
        )


# User Exceptions
class UserNotFoundError(AppException):
    """Exception raised when user is not found."""

    def __init__(self, user_id: Optional[str] = None) -> None:
        """
        Initialize user not found error.

        Args:
            user_id: User ID that was not found. Defaults to None.
        """
        message = f"ユーザーが見つかりません: {user_id}" if user_id else "ユーザーが見つかりません"
        super().__init__(
            code=ErrorCode.USER_NOT_FOUND,
            message=message,
            status_code=404,
        )


class UserAlreadyExistsError(AppException):
    """Exception raised when user already exists."""

    def __init__(self, field: str = "username") -> None:
        """
        Initialize user already exists error.

        Args:
            field: The field that already exists. Defaults to "username".
        """
        if field == "username":
            message = "このユーザー名は既に使用されています"
        elif field == "email":
            message = "このメールアドレスは既に登録されています"
        else:
            message = "ユーザーは既に存在します"
        super().__init__(
            code=ErrorCode.USER_ALREADY_EXISTS,
            message=message,
            status_code=409,
        )


class PasswordMismatchError(AppException):
    """Exception raised when password doesn't match."""

    def __init__(self, message: str = "パスワードが一致しません") -> None:
        """
        Initialize password mismatch error.

        Args:
            message: Error message. Defaults to "パスワードが一致しません".
        """
        super().__init__(
            code=ErrorCode.PASSWORD_MISMATCH,
            message=message,
            status_code=400,
        )


# Resource Exceptions
class NotFoundError(AppException):
    """Generic not found exception."""

    def __init__(self, resource: str, resource_id: Optional[str] = None) -> None:
        """
        Initialize not found error.

        Args:
            resource: Resource type name.
            resource_id: Resource ID that was not found. Defaults to None.
        """
        message = f"{resource}が見つかりません: {resource_id}" if resource_id else f"{resource}が見つかりません"
        super().__init__(
            code=f"{resource.upper()}_NOT_FOUND",
            message=message,
            status_code=404,
        )


class AlreadyExistsError(AppException):
    """Generic already exists exception."""

    def __init__(self, resource: str, field: Optional[str] = None) -> None:
        """
        Initialize already exists error.

        Args:
            resource: Resource type name.
            field: Field that caused the conflict. Defaults to None.
        """
        message = f"{resource}は既に存在します"
        if field:
            message = f"この{field}は既に使用されています"
        super().__init__(
            code=f"{resource.upper()}_ALREADY_EXISTS",
            message=message,
            status_code=409,
        )


class ConflictError(AppException):
    """Exception raised for conflict errors (e.g., duplicate entries)."""

    def __init__(self, message: str = "リソースが競合しています") -> None:
        """
        Initialize conflict error.

        Args:
            message: Error message. Defaults to "リソースが競合しています".
        """
        super().__init__(
            code="CONFLICT",
            message=message,
            status_code=409,
        )


# Validation Exceptions
class ValidationError(AppException):
    """Exception raised for validation failures."""

    def __init__(self, message: str, details: Optional[List[Any]] = None) -> None:
        """
        Initialize validation error.

        Args:
            message: Error message.
            details: Validation error details. Defaults to None.
        """
        super().__init__(
            code=ErrorCode.VALIDATION_ERROR,
            message=message,
            status_code=422,
            details=details,
        )


class InvalidParameterError(AppException):
    """Exception raised for invalid parameters."""

    def __init__(self, param: str, message: Optional[str] = None) -> None:
        """
        Initialize invalid parameter error.

        Args:
            param: Parameter name.
            message: Custom error message. Defaults to None.
        """
        msg = message or f"パラメータ '{param}' が不正です"
        super().__init__(
            code=ErrorCode.INVALID_PARAMETER,
            message=msg,
            status_code=400,
        )


# File Exceptions
class InvalidFileTypeError(AppException):
    """Exception raised for invalid file types."""

    def __init__(self, allowed_types: Optional[List[str]] = None) -> None:
        """
        Initialize invalid file type error.

        Args:
            allowed_types: List of allowed file types. Defaults to None.
        """
        message = "サポートされていないファイル形式です"
        if allowed_types:
            message += f"。許可されている形式: {', '.join(allowed_types)}"
        super().__init__(
            code=ErrorCode.INVALID_FILE_TYPE,
            message=message,
            status_code=400,
        )


class FileTooLargeError(AppException):
    """Exception raised when file exceeds size limit."""

    def __init__(self, max_size_mb: int = 100) -> None:
        """
        Initialize file too large error.

        Args:
            max_size_mb: Maximum allowed file size in MB. Defaults to 100.
        """
        super().__init__(
            code=ErrorCode.FILE_TOO_LARGE,
            message=f"ファイルサイズが上限（{max_size_mb}MB）を超えています",
            status_code=400,
        )


class FileNotFoundError(AppException):
    """Exception raised when file is not found."""

    def __init__(self, file_path: Optional[str] = None) -> None:
        """
        Initialize file not found error.

        Args:
            file_path: Path to the file that was not found. Defaults to None.
        """
        message = f"ファイルが見つかりません: {file_path}" if file_path else "ファイルが見つかりません"
        super().__init__(
            code=ErrorCode.FILE_NOT_FOUND,
            message=message,
            status_code=404,
        )


# Server Exceptions
class InternalServerError(AppException):
    """Exception raised for internal server errors."""

    def __init__(self, message: str = "内部エラーが発生しました") -> None:
        """
        Initialize internal server error.

        Args:
            message: Error message. Defaults to "内部エラーが発生しました".
        """
        super().__init__(
            code=ErrorCode.INTERNAL_ERROR,
            message=message,
            status_code=500,
        )


class DatabaseError(AppException):
    """Exception raised for database errors."""

    def __init__(self, message: str = "データベースエラーが発生しました") -> None:
        """
        Initialize database error.

        Args:
            message: Error message. Defaults to "データベースエラーが発生しました".
        """
        super().__init__(
            code=ErrorCode.DATABASE_ERROR,
            message=message,
            status_code=500,
        )


class ExternalAPIError(AppException):
    """Exception raised for external API errors."""

    def __init__(self, service: str, message: Optional[str] = None) -> None:
        """
        Initialize external API error.

        Args:
            service: External service name.
            message: Custom error message. Defaults to None.
        """
        msg = message or f"外部サービス（{service}）との通信に失敗しました"
        super().__init__(
            code=ErrorCode.EXTERNAL_API_ERROR,
            message=msg,
            status_code=502,
        )


class ServiceUnavailableError(AppException):
    """Exception raised when a service is unavailable."""

    def __init__(self, message: str = "サービスが利用できません") -> None:
        """
        Initialize service unavailable error.

        Args:
            message: Error message. Defaults to "サービスが利用できません".
        """
        super().__init__(
            code="SERVICE_UNAVAILABLE",
            message=message,
            status_code=503,
        )
