"""
Tag Schemas.

タグ関連のPydanticスキーマ定義。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class TagBase(BaseModel):
    """Base schema for Tag."""

    name: str = Field(..., min_length=1, max_length=50, description="タグ名")


class TagCreate(TagBase):
    """Schema for creating a tag."""

    glossary_id: Optional[UUID] = Field(None, description="用語集ID")


class TagUpdate(BaseModel):
    """Schema for updating a tag."""

    name: Optional[str] = Field(None, min_length=1, max_length=50, description="タグ名")
    glossary_id: Optional[UUID] = Field(None, description="用語集ID")


class TagResponse(BaseModel):
    """Schema for Tag response."""

    id: UUID
    name: str
    glossary_id: Optional[UUID] = None
    is_auto: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TagListResponse(BaseModel):
    """Schema for paginated tag list response."""

    items: list[TagResponse]
    total: int
    skip: int
    limit: int


class TagSuggestResponse(BaseModel):
    """Schema for tag suggestion response."""

    suggestions: list[TagResponse]


class MediaTagsRequest(BaseModel):
    """Schema for adding tags to media."""

    tag_ids: list[UUID] = Field(default=[], description="タグIDリスト")
    tag_names: list[str] = Field(default=[], description="タグ名リスト（新規作成用）")


class MediaTagsResponse(BaseModel):
    """Schema for media tags response."""

    media_id: UUID
    tags: list[TagResponse]
    added_count: int = 0
