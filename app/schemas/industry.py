"""
Industry and Usage Schemas.

業界・用途関連のPydanticスキーマ定義。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class UsageBase(BaseModel):
    """Base schema for Usage."""

    name: str = Field(..., min_length=1, max_length=100, description="用途名")
    description: Optional[str] = Field(None, description="説明")


class UsageCreate(UsageBase):
    """Schema for creating a usage."""

    pass


class UsageUpdate(BaseModel):
    """Schema for updating a usage."""

    name: Optional[str] = Field(None, min_length=1, max_length=100, description="用途名")
    description: Optional[str] = Field(None, description="説明")
    industry_id: Optional[UUID] = Field(None, description="業界ID")


class UsageResponse(BaseModel):
    """Schema for Usage response."""

    id: UUID
    name: str
    industry_id: UUID
    description: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class UsageDetailResponse(UsageResponse):
    """Schema for Usage detail response with industry."""

    industry_name: Optional[str] = None
    media_count: int = 0

    model_config = {"from_attributes": True}


class IndustryBase(BaseModel):
    """Base schema for Industry."""

    name: str = Field(..., min_length=1, max_length=100, description="業界名")
    description: Optional[str] = Field(None, description="説明")


class IndustryCreate(IndustryBase):
    """Schema for creating an industry."""

    pass


class IndustryUpdate(BaseModel):
    """Schema for updating an industry."""

    name: Optional[str] = Field(None, min_length=1, max_length=100, description="業界名")
    description: Optional[str] = Field(None, description="説明")


class IndustryResponse(BaseModel):
    """Schema for Industry response."""

    id: UUID
    name: str
    description: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class IndustryDetailResponse(IndustryResponse):
    """Schema for Industry detail response with usages."""

    usages: list[UsageResponse] = []
    usage_count: int = 0

    model_config = {"from_attributes": True}


class IndustryListResponse(BaseModel):
    """Schema for paginated industry list response."""

    items: list[IndustryResponse]
    total: int
    skip: int
    limit: int


class UsageListResponse(BaseModel):
    """Schema for paginated usage list response."""

    items: list[UsageResponse]
    total: int
    skip: int
    limit: int


class MediaAssociationRequest(BaseModel):
    """Schema for media association request."""

    media_id: UUID = Field(..., description="メディアID")


class AssociationResponse(BaseModel):
    """Schema for association response."""

    success: bool
    message: str
