"""
YouTube Schemas.

YouTube連携関連のPydanticスキーマ定義。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class YouTubeRegisterRequest(BaseModel):
    """Schema for YouTube video registration request."""

    url: str = Field(..., min_length=1, max_length=500, description="YouTube URL")
    title: Optional[str] = Field(None, max_length=200, description="タイトル（省略時は自動取得）")
    description: Optional[str] = Field(None, description="説明文（省略時は自動取得）")

    @field_validator("url")
    @classmethod
    def validate_youtube_url(cls, v: str) -> str:
        """Validate that URL looks like a YouTube URL."""
        v = v.strip()
        if not any(domain in v.lower() for domain in ["youtube.com", "youtu.be"]):
            raise ValueError("YouTube URLを入力してください")
        return v


class YouTubeVideoInfoResponse(BaseModel):
    """Schema for YouTube video info response."""

    video_id: str
    title: str
    description: Optional[str] = None
    thumbnail_url: str
    channel_title: Optional[str] = None
    published_at: Optional[str] = None
    duration: Optional[str] = None
    duration_seconds: Optional[int] = None
    duration_formatted: Optional[str] = None
    embed_url: str
    watch_url: str


class YouTubeRegisterResponse(BaseModel):
    """Schema for YouTube video registration response."""

    id: UUID
    video_id: str
    title: str
    description: Optional[str] = None
    thumbnail_url: str
    youtube_url: str
    embed_url: str
    channel_title: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class YouTubePreviewRequest(BaseModel):
    """Schema for YouTube video preview request."""

    url: str = Field(..., min_length=1, max_length=500, description="YouTube URL")

    @field_validator("url")
    @classmethod
    def validate_youtube_url(cls, v: str) -> str:
        """Validate that URL looks like a YouTube URL."""
        v = v.strip()
        if not any(domain in v.lower() for domain in ["youtube.com", "youtu.be"]):
            raise ValueError("YouTube URLを入力してください")
        return v
