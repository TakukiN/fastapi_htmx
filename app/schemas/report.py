"""
Report Schemas.

レポート関連のPydanticスキーマ定義。
"""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class VisitorResponse(BaseModel):
    """Schema for visitor in response."""

    id: UUID
    user_id: UUID
    username: Optional[str] = None
    display_name: Optional[str] = None

    model_config = {"from_attributes": True}


class ReportBase(BaseModel):
    """Base schema for Report."""

    title: str = Field(..., min_length=1, max_length=200, description="タイトル")
    visit_date: date = Field(..., description="出張日")
    content: Optional[str] = Field(None, description="レポート内容")


class ReportCreate(ReportBase):
    """Schema for creating a report."""

    visitor_ids: Optional[list[UUID]] = Field(None, description="同行者ユーザーIDリスト")
    company_ids: Optional[list[UUID]] = Field(None, description="関連会社IDリスト")


class ReportUpdate(BaseModel):
    """Schema for updating a report."""

    title: Optional[str] = Field(None, min_length=1, max_length=200, description="タイトル")
    visit_date: Optional[date] = Field(None, description="出張日")
    content: Optional[str] = Field(None, description="レポート内容")


class ReportResponse(BaseModel):
    """Schema for Report response."""

    id: UUID
    user_id: UUID
    title: str
    visit_date: date
    content: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CompanyBriefResponse(BaseModel):
    """Brief schema for Company in report response."""

    id: UUID
    name: str
    type: str

    model_config = {"from_attributes": True}


class MediaBriefResponse(BaseModel):
    """Brief schema for Media in report response."""

    id: UUID
    type: str
    title: Optional[str] = None
    thumbnail_path: Optional[str] = None

    model_config = {"from_attributes": True}


class UserBriefResponse(BaseModel):
    """Brief schema for User in report response."""

    id: UUID
    username: str
    display_name: Optional[str] = None

    model_config = {"from_attributes": True}


class ReportDetailResponse(ReportResponse):
    """Schema for Report detail response with relations."""

    user: Optional[UserBriefResponse] = None
    visitors: list[VisitorResponse] = []
    companies: list[CompanyBriefResponse] = []
    medias: list[MediaBriefResponse] = []
    visitor_count: int = 0
    company_count: int = 0
    media_count: int = 0

    model_config = {"from_attributes": True}


class ReportListResponse(BaseModel):
    """Schema for paginated report list response."""

    items: list[ReportResponse]
    total: int
    skip: int
    limit: int


class VisitorRequest(BaseModel):
    """Schema for adding a visitor."""

    user_id: UUID = Field(..., description="同行者ユーザーID")


class MediaAssociationRequest(BaseModel):
    """Schema for media association request."""

    media_id: UUID = Field(..., description="メディアID")


class CompanyAssociationRequest(BaseModel):
    """Schema for company association request."""

    company_id: UUID = Field(..., description="会社ID")


class AssociationResponse(BaseModel):
    """Schema for association response."""

    success: bool
    message: str
