"""
Similarity Schemas.

類似検索関連のPydanticスキーマ定義。
"""

from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class SimilarityScoreResponse(BaseModel):
    """Schema for similarity score response."""

    media_id: UUID
    total_score: float = Field(..., ge=0.0, le=1.0, description="総合類似度スコア")
    tag_score: float = Field(..., ge=0.0, le=1.0, description="タグ類似度スコア")
    title_score: float = Field(..., ge=0.0, le=1.0, description="タイトル類似度スコア")
    description_score: float = Field(..., ge=0.0, le=1.0, description="説明類似度スコア")
    comment_score: float = Field(..., ge=0.0, le=1.0, description="コメント類似度スコア")


class SimilarMediaResponse(BaseModel):
    """Schema for similar media response."""

    id: UUID
    title: Optional[str] = None
    thumbnail_path: Optional[str] = None
    type: str
    similarity: SimilarityScoreResponse


class SimilarMediaListResponse(BaseModel):
    """Schema for similar media list response."""

    source_media_id: UUID
    items: list[SimilarMediaResponse]
    total: int


class SimilarSearchRequest(BaseModel):
    """Schema for similar search request."""

    media_id: Optional[UUID] = Field(None, description="類似検索元のメディアID")
    tags: Optional[list[str]] = Field(None, description="類似検索用タグリスト")
    title: Optional[str] = Field(None, description="類似検索用タイトル")
    limit: int = Field(10, ge=1, le=50, description="取得件数")
    min_score: float = Field(0.1, ge=0.0, le=1.0, description="最小類似度スコア")
    include_comments: bool = Field(False, description="コメント類似度を含めるか")
    media_type: Optional[str] = Field(None, description="メディア種別フィルタ")


class SimilarityWeightsResponse(BaseModel):
    """Schema for similarity weights response."""

    tag: float = Field(..., description="タグ類似度の重み")
    title: float = Field(..., description="タイトル類似度の重み")
    description: float = Field(..., description="説明類似度の重み")
    comment: float = Field(..., description="コメント類似度の重み")


class TextSimilarityRequest(BaseModel):
    """Schema for text similarity calculation request."""

    text_a: str = Field(..., min_length=1, description="比較テキスト1")
    text_b: str = Field(..., min_length=1, description="比較テキスト2")


class TextSimilarityResponse(BaseModel):
    """Schema for text similarity response."""

    jaccard_similarity: float = Field(..., description="Jaccard類似度")
    levenshtein_similarity: float = Field(..., description="レーベンシュタイン類似度")
    keywords_a: list[str] = Field(..., description="テキスト1のキーワード")
    keywords_b: list[str] = Field(..., description="テキスト2のキーワード")
    common_keywords: list[str] = Field(..., description="共通キーワード")
