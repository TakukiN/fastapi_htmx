"""
Application Configuration.

環境変数から設定を読み込み、アプリケーション全体で使用する設定を管理する。
"""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Attributes:
        DATABASE_URL: PostgreSQL connection URL.
        REDIS_URL: Redis connection URL.
        SESSION_SECRET_KEY: Secret key for session encryption.
        SESSION_EXPIRE_SECONDS: Session expiration time in seconds.
        BCRYPT_ROUNDS: Number of bcrypt hashing rounds.
        CSRF_SECRET: Secret key for CSRF token generation.
        APP_NAME: Application display name.
        DEBUG: Debug mode flag.
        ALLOWED_ORIGINS: List of allowed CORS origins.
        YOUTUBE_API_KEY: YouTube Data API key.
        SMTP_HOST: SMTP server hostname.
        SMTP_PORT: SMTP server port.
        SMTP_USER: SMTP authentication username.
        SMTP_PASSWORD: SMTP authentication password.
        SMTP_FROM_EMAIL: Default sender email address.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Database Configuration
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/media_sharing"

    # Redis Configuration
    REDIS_URL: str = "redis://localhost:6379/0"

    # Session Configuration
    SESSION_SECRET_KEY: str = "your-secret-key-change-in-production"
    SESSION_EXPIRE_SECONDS: int = 86400  # 24 hours

    # Security Configuration
    BCRYPT_ROUNDS: int = 12
    CSRF_SECRET: str = "csrf-secret-key-change-in-production"

    # Application Configuration
    APP_NAME: str = "画像・動画共有システム"
    DEBUG: bool = False
    ALLOWED_ORIGINS: List[str] = ["http://localhost:8000", "http://127.0.0.1:8000"]

    # YouTube API Configuration (Optional)
    YOUTUBE_API_KEY: str = ""

    # SMTP Configuration (Optional)
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@example.com"

    # File Storage Configuration
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE: int = 100 * 1024 * 1024  # 100MB
    ALLOWED_IMAGE_EXTENSIONS: List[str] = [".jpg", ".jpeg", ".png", ".gif", ".webp"]
    ALLOWED_VIDEO_EXTENSIONS: List[str] = [".mp4", ".mov", ".avi", ".webm"]

    # Pagination Configuration
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    # BLIP2 Configuration
    BLIP2_MODEL_NAME: str = "Salesforce/blip2-opt-2.7b"
    BLIP2_DEVICE: str = "cpu"  # "cpu" or "cuda"
    BLIP2_ENABLED: bool = False  # Set to True when model is available
    BLIP2_MAX_CAPTION_LENGTH: int = 100
    BLIP2_BATCH_SIZE: int = 4


@lru_cache
def get_settings() -> Settings:
    """
    Get cached application settings.

    Returns:
        Settings: Application settings instance.
    """
    return Settings()


settings = get_settings()
