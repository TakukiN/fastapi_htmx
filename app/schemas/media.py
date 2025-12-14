"""
Media Schemas.

メディア関連のPydanticスキーマ定義。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class MediaBase(BaseModel):
    """Base schema for Media."""

    title: Optional[str] = Field(None, max_length=200, description="タイトル")
    description: Optional[str] = Field(None, description="説明文")
    shot_at: Optional[datetime] = Field(None, description="撮影日時")


class MediaCreate(MediaBase):
    """Schema for creating a media (single file path registration)."""

    file_path: Optional[str] = Field(None, max_length=500, description="ファイルパス")
    youtube_url: Optional[str] = Field(None, max_length=500, description="YouTube URL")

    @field_validator("file_path", "youtube_url")
    @classmethod
    def validate_at_least_one(cls, v, info):
        """Validate that at least one of file_path or youtube_url is provided."""
        # This validation is handled at the API level
        return v


class MediaCreateBulk(BaseModel):
    """Schema for bulk media registration."""

    directory_path: str = Field(..., description="登録対象のディレクトリパス")
    recursive: bool = Field(True, description="サブフォルダも検索するか")


class MediaUpdate(MediaBase):
    """Schema for updating a media."""

    pass


class TagResponse(BaseModel):
    """Schema for Tag in response."""

    id: UUID
    name: str
    is_auto: bool

    model_config = {"from_attributes": True}


class MediaResponse(BaseModel):
    """Schema for Media response."""

    id: UUID
    user_id: UUID
    type: str
    file_path: Optional[str] = None
    youtube_url: Optional[str] = None
    youtube_video_id: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    thumbnail_path: Optional[str] = None
    shot_at: Optional[datetime] = None
    view_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MediaDetailResponse(MediaResponse):
    """Schema for Media detail response with tags."""

    tags: list[TagResponse] = []
    like_count: int = 0
    favorite_count: int = 0

    model_config = {"from_attributes": True}


class MediaListResponse(BaseModel):
    """Schema for paginated media list response."""

    items: list[MediaResponse]
    total: int
    skip: int
    limit: int


class MediaBulkCreateResponse(BaseModel):
    """Schema for bulk media creation response."""

    created_count: int
    skipped_count: int
    errors: list[str] = []
    created_ids: list[UUID] = []


class ShareUrlResponse(BaseModel):
    """Schema for share URL response."""

    media_id: UUID
    share_url: str
    expires_at: Optional[datetime] = None
