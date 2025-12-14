"""
Company Schemas.

会社関連のPydanticスキーマ定義。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class CompanyLocationBase(BaseModel):
    """Base schema for CompanyLocation."""

    address: Optional[str] = Field(None, max_length=500, description="住所")
    google_map_url: Optional[str] = Field(None, max_length=1000, description="GoogleMapURL")
    latitude: Optional[float] = Field(None, ge=-90, le=90, description="緯度")
    longitude: Optional[float] = Field(None, ge=-180, le=180, description="経度")
    is_primary: bool = Field(False, description="主要所在地フラグ")


class CompanyLocationCreate(CompanyLocationBase):
    """Schema for creating a company location."""

    pass


class CompanyLocationUpdate(BaseModel):
    """Schema for updating a company location."""

    address: Optional[str] = Field(None, max_length=500, description="住所")
    google_map_url: Optional[str] = Field(None, max_length=1000, description="GoogleMapURL")
    latitude: Optional[float] = Field(None, ge=-90, le=90, description="緯度")
    longitude: Optional[float] = Field(None, ge=-180, le=180, description="経度")
    is_primary: Optional[bool] = Field(None, description="主要所在地フラグ")


class CompanyLocationResponse(CompanyLocationBase):
    """Schema for CompanyLocation response."""

    id: UUID
    company_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CompanyBase(BaseModel):
    """Base schema for Company."""

    name: str = Field(..., min_length=1, max_length=200, description="会社名")
    type: str = Field(..., description="会社種別（competitor/customer/own）")
    url: Optional[str] = Field(None, max_length=500, description="会社URL")
    description: Optional[str] = Field(None, description="説明")

    @field_validator("type")
    @classmethod
    def validate_company_type(cls, v: str) -> str:
        """Validate company type."""
        valid_types = ("competitor", "customer", "own")
        if v not in valid_types:
            raise ValueError(f"会社種別は {', '.join(valid_types)} のいずれかである必要があります")
        return v


class CompanyCreate(CompanyBase):
    """Schema for creating a company."""

    pass


class CompanyUpdate(BaseModel):
    """Schema for updating a company."""

    name: Optional[str] = Field(None, min_length=1, max_length=200, description="会社名")
    type: Optional[str] = Field(None, description="会社種別（competitor/customer/own）")
    url: Optional[str] = Field(None, max_length=500, description="会社URL")
    description: Optional[str] = Field(None, description="説明")

    @field_validator("type")
    @classmethod
    def validate_company_type(cls, v: Optional[str]) -> Optional[str]:
        """Validate company type."""
        if v is None:
            return v
        valid_types = ("competitor", "customer", "own")
        if v not in valid_types:
            raise ValueError(f"会社種別は {', '.join(valid_types)} のいずれかである必要があります")
        return v


class CompanyResponse(BaseModel):
    """Schema for Company response."""

    id: UUID
    name: str
    type: str
    url: Optional[str] = None
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CompanyDetailResponse(CompanyResponse):
    """Schema for Company detail response with locations."""

    locations: list[CompanyLocationResponse] = []
    location_count: int = 0
    media_count: int = 0

    model_config = {"from_attributes": True}


class CompanyListResponse(BaseModel):
    """Schema for paginated company list response."""

    items: list[CompanyResponse]
    total: int
    skip: int
    limit: int


class MediaAssociationRequest(BaseModel):
    """Schema for media association request."""

    media_id: UUID = Field(..., description="メディアID")


class MediaAssociationResponse(BaseModel):
    """Schema for media association response."""

    success: bool
    message: str
