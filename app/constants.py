"""
Application Constants.

アプリケーション全体で使用する定数を定義する。
"""

from enum import Enum


class UserRole(str, Enum):
    """User role enumeration."""

    ADMIN = "admin"
    USER = "user"


class MediaType(str, Enum):
    """Media type enumeration."""

    IMAGE = "image"
    VIDEO = "video"
    YOUTUBE = "youtube"


class NotificationType(str, Enum):
    """Notification type enumeration."""

    NEW_MEDIA = "new_media"
    NEW_COMMENT = "new_comment"
    COMMENT_REPLY = "comment_reply"
    LIKE = "like"
    MENTION = "mention"


class SortOrder(str, Enum):
    """Sort order enumeration."""

    ASC = "asc"
    DESC = "desc"


class MediaSortField(str, Enum):
    """Media sort field enumeration."""

    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    TITLE = "title"
    VIEW_COUNT = "view_count"
    LIKE_COUNT = "like_count"
    COMMENT_COUNT = "comment_count"


class CompanyType(str, Enum):
    """Company type enumeration."""

    OWN = "own"
    COMPETITOR = "competitor"
    CUSTOMER = "customer"


class ReportType(str, Enum):
    """Report type enumeration."""

    VISIT = "visit"
    EXHIBITION = "exhibition"
    OTHER = "other"


class SurveyQuestionType(str, Enum):
    """Survey question type enumeration."""

    TEXT = "text"
    SINGLE_CHOICE = "single_choice"
    MULTIPLE_CHOICE = "multiple_choice"
    RATING = "rating"


# Error codes
class ErrorCode:
    """Application error codes."""

    # Authentication errors (1000-1099)
    INVALID_CREDENTIALS = "AUTH_001"
    TOKEN_EXPIRED = "AUTH_002"
    TOKEN_INVALID = "AUTH_003"
    UNAUTHORIZED = "AUTH_004"
    FORBIDDEN = "AUTH_005"
    SESSION_EXPIRED = "AUTH_006"
    CSRF_INVALID = "AUTH_007"

    # User errors (1100-1199)
    USER_NOT_FOUND = "USER_001"
    USER_ALREADY_EXISTS = "USER_002"
    USER_INACTIVE = "USER_003"
    PASSWORD_MISMATCH = "USER_004"
    PASSWORD_TOO_WEAK = "USER_005"

    # Media errors (2000-2099)
    MEDIA_NOT_FOUND = "MEDIA_001"
    MEDIA_ACCESS_DENIED = "MEDIA_002"
    INVALID_FILE_TYPE = "MEDIA_003"
    FILE_TOO_LARGE = "MEDIA_004"
    FILE_NOT_FOUND = "MEDIA_005"

    # Tag errors (2100-2199)
    TAG_NOT_FOUND = "TAG_001"
    TAG_ALREADY_EXISTS = "TAG_002"

    # Comment errors (3000-3099)
    COMMENT_NOT_FOUND = "COMMENT_001"
    COMMENT_ACCESS_DENIED = "COMMENT_002"

    # Company errors (4000-4099)
    COMPANY_NOT_FOUND = "COMPANY_001"
    COMPANY_ALREADY_EXISTS = "COMPANY_002"

    # Report errors (4100-4199)
    REPORT_NOT_FOUND = "REPORT_001"
    REPORT_ACCESS_DENIED = "REPORT_002"

    # Validation errors (5000-5099)
    VALIDATION_ERROR = "VALID_001"
    INVALID_PARAMETER = "VALID_002"

    # Server errors (9000-9099)
    INTERNAL_ERROR = "SERVER_001"
    DATABASE_ERROR = "SERVER_002"
    EXTERNAL_API_ERROR = "SERVER_003"


# HTTP status messages
HTTP_STATUS_MESSAGES = {
    400: "Bad Request",
    401: "Unauthorized",
    403: "Forbidden",
    404: "Not Found",
    409: "Conflict",
    422: "Unprocessable Entity",
    500: "Internal Server Error",
    502: "Bad Gateway",
    503: "Service Unavailable",
}

# Pagination defaults
DEFAULT_PAGE = 1
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# Cache TTL (seconds)
CACHE_TTL_SHORT = 60  # 1 minute
CACHE_TTL_MEDIUM = 300  # 5 minutes
CACHE_TTL_LONG = 3600  # 1 hour
CACHE_TTL_DAY = 86400  # 24 hours

# Session keys
SESSION_USER_ID_KEY = "user_id"
SESSION_CSRF_TOKEN_KEY = "csrf_token"
