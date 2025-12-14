"""
Social Schemas.

いいね・お気に入り関連のPydanticスキーマ定義。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


# ============== Like Schemas ==============


class LikeBase(BaseModel):
    """Base schema for Like."""

    media_id: UUID


class LikeCreate(LikeBase):
    """Schema for creating a like."""

    pass


class LikeResponse(LikeBase):
    """Schema for like response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    created_at: datetime


# ============== Favorite Schemas ==============


class FavoriteBase(BaseModel):
    """Base schema for Favorite."""

    media_id: UUID


class FavoriteCreate(FavoriteBase):
    """Schema for creating a favorite."""

    pass


class FavoriteResponse(FavoriteBase):
    """Schema for favorite response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    created_at: datetime


# ============== Toggle Response Schemas ==============


class ToggleLikeResponse(BaseModel):
    """Schema for toggle like response."""

    media_id: UUID
    is_liked: bool
    like_count: int


class ToggleFavoriteResponse(BaseModel):
    """Schema for toggle favorite response."""

    media_id: UUID
    is_favorited: bool
    favorite_count: int


# ============== Social Stats Schema ==============


class SocialStatsResponse(BaseModel):
    """Schema for social statistics response."""

    media_id: UUID
    like_count: int
    favorite_count: int
    is_liked: bool
    is_favorited: bool


# ============== View Record Response ==============


class ViewRecordResponse(BaseModel):
    """Schema for view record response."""

    media_id: UUID
    view_counted: bool
    view_count: int
