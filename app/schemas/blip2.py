"""
BLIP2 Schemas.

BLIP2連携関連のPydanticスキーマ定義。
"""

from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class AutoTagRequest(BaseModel):
    """Schema for auto-tag request."""

    apply_tags: bool = Field(
        True,
        description="生成されたタグを自動的に適用するか",
    )
    overwrite: bool = Field(
        False,
        description="既存のAIタグを上書きするか",
    )


class AutoTagResponse(BaseModel):
    """Schema for auto-tag response."""

    media_id: UUID
    caption: str
    suggested_tags: list[str]
    applied_tags: list[str]
    existing_tags: list[str]
    model: str
    success: bool
    message: Optional[str] = None


class BatchAutoTagRequest(BaseModel):
    """Schema for batch auto-tag request."""

    media_ids: list[UUID] = Field(
        ...,
        min_length=1,
        max_length=100,
        description="タグ付け対象のメディアID（最大100件）",
    )
    apply_tags: bool = Field(
        True,
        description="生成されたタグを自動的に適用するか",
    )
    overwrite: bool = Field(
        False,
        description="既存のAIタグを上書きするか",
    )


class BatchAutoTagResponse(BaseModel):
    """Schema for batch auto-tag response."""

    total: int
    success_count: int
    error_count: int
    results: list[AutoTagResponse]


class CaptionGenerateRequest(BaseModel):
    """Schema for caption generation request."""

    image_path: str = Field(
        ...,
        min_length=1,
        description="画像ファイルパス",
    )


class CaptionGenerateResponse(BaseModel):
    """Schema for caption generation response."""

    caption: str
    tags: list[str]
    tag_count: int
    model: str
    enabled: bool


class BLIP2StatusResponse(BaseModel):
    """Schema for BLIP2 status response."""

    enabled: bool
    model_name: str
    device: str
    model_loaded: bool
