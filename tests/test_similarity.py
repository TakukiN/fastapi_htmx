"""
Similarity Search Tests.

類似検索関連のテストケースを定義する（担当C）。
"""

import uuid
from typing import List, Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.similarity_service import SimilarityService, SimilarityScore
from app.schemas.similarity import (
    SimilarSearchRequest,
    SimilarMediaResponse,
    SimilarMediaListResponse,
    SimilarityScoreResponse,
    SimilarityWeightsResponse,
    TextSimilarityRequest,
    TextSimilarityResponse,
)


# ============================================================
# Similarity Calculation Tests
# ============================================================


class TestSimilarityCalculations:
    """Tests for similarity calculation algorithms."""

    @pytest.fixture
    def mock_session(self) -> AsyncMock:
        """Create mock database session."""
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def service(self, mock_session: AsyncMock) -> SimilarityService:
        """Create service instance."""
        return SimilarityService(mock_session)

    # ---------------------------------------------------------
    # Jaccard Coefficient (Tag Similarity) Tests
    # ---------------------------------------------------------

    def test_jaccard_identical_sets(self, service: SimilarityService) -> None:
        """同一タグセットのJaccard係数."""
        tags_a = ["tag1", "tag2", "tag3"]
        tags_b = ["tag1", "tag2", "tag3"]

        similarity = service.calculate_tag_similarity(tags_a, tags_b)

        assert similarity == 1.0

    def test_jaccard_completely_different(self, service: SimilarityService) -> None:
        """完全に異なるタグセットのJaccard係数."""
        tags_a = ["tag1", "tag2"]
        tags_b = ["tag3", "tag4"]

        similarity = service.calculate_tag_similarity(tags_a, tags_b)

        assert similarity == 0.0

    def test_jaccard_partial_overlap(self, service: SimilarityService) -> None:
        """部分的に重なるタグセットのJaccard係数."""
        tags_a = ["tag1", "tag2", "tag3"]
        tags_b = ["tag2", "tag3", "tag4"]

        similarity = service.calculate_tag_similarity(tags_a, tags_b)

        # Intersection: {tag2, tag3} = 2
        # Union: {tag1, tag2, tag3, tag4} = 4
        # Jaccard = 2/4 = 0.5
        assert similarity == 0.5

    def test_jaccard_empty_sets(self, service: SimilarityService) -> None:
        """空のタグセットのJaccard係数."""
        tags_a: list[str] = []
        tags_b: list[str] = []

        similarity = service.calculate_tag_similarity(tags_a, tags_b)

        assert similarity == 0.0

    def test_jaccard_one_empty_set(self, service: SimilarityService) -> None:
        """片方が空のタグセットのJaccard係数."""
        tags_a = ["tag1", "tag2"]
        tags_b: list[str] = []

        similarity = service.calculate_tag_similarity(tags_a, tags_b)

        assert similarity == 0.0

    def test_jaccard_case_insensitive(self, service: SimilarityService) -> None:
        """大文字小文字を区別しないJaccard係数."""
        tags_a = ["Tag1", "TAG2"]
        tags_b = ["tag1", "tag2"]

        similarity = service.calculate_tag_similarity(tags_a, tags_b)

        assert similarity == 1.0

    # ---------------------------------------------------------
    # Title Similarity Tests
    # ---------------------------------------------------------

    def test_title_similarity_identical(self, service: SimilarityService) -> None:
        """同一タイトルの類似度."""
        title_a = "テスト画像タイトル"
        title_b = "テスト画像タイトル"

        similarity = service.calculate_title_similarity(title_a, title_b)

        assert similarity == 1.0

    def test_title_similarity_empty_strings(self, service: SimilarityService) -> None:
        """空タイトルの類似度."""
        title_a = ""
        title_b = ""

        similarity = service.calculate_title_similarity(title_a, title_b)

        # Empty strings return 0 per implementation
        assert similarity == 0.0

    def test_title_similarity_one_empty(self, service: SimilarityService) -> None:
        """片方が空のタイトルの類似度."""
        title_a = "test"
        title_b = ""

        similarity = service.calculate_title_similarity(title_a, title_b)

        assert similarity == 0.0

    def test_title_similarity_none_values(self, service: SimilarityService) -> None:
        """Noneタイトルの類似度."""
        similarity = service.calculate_title_similarity(None, None)
        assert similarity == 0.0

        similarity = service.calculate_title_similarity("test", None)
        assert similarity == 0.0

    # ---------------------------------------------------------
    # Description Similarity Tests
    # ---------------------------------------------------------

    def test_description_similarity_identical(
        self, service: SimilarityService
    ) -> None:
        """同一説明文の類似度."""
        desc = "これはテストの説明文です"
        similarity = service.calculate_description_similarity(desc, desc)
        assert similarity == 1.0

    def test_description_similarity_empty(self, service: SimilarityService) -> None:
        """空の説明文の類似度."""
        similarity = service.calculate_description_similarity("", "")
        assert similarity == 0.0

    def test_description_similarity_none(self, service: SimilarityService) -> None:
        """None説明文の類似度."""
        similarity = service.calculate_description_similarity(None, None)
        assert similarity == 0.0

    # ---------------------------------------------------------
    # Comment Similarity Tests
    # ---------------------------------------------------------

    def test_comment_similarity_identical(self, service: SimilarityService) -> None:
        """同一コメントの類似度."""
        comments = ["コメント1", "コメント2"]
        similarity = service.calculate_comment_similarity(comments, comments)
        assert similarity == 1.0

    def test_comment_similarity_empty(self, service: SimilarityService) -> None:
        """空のコメントリストの類似度."""
        similarity = service.calculate_comment_similarity([], [])
        assert similarity == 0.0

    def test_comment_similarity_one_empty(self, service: SimilarityService) -> None:
        """片方が空のコメントリストの類似度."""
        similarity = service.calculate_comment_similarity(["コメント"], [])
        assert similarity == 0.0

    # ---------------------------------------------------------
    # Total Similarity Tests
    # ---------------------------------------------------------

    def test_total_similarity_calculation(self, service: SimilarityService) -> None:
        """総合類似度の計算."""
        total = service.calculate_total_similarity(
            tag_score=1.0,
            title_score=1.0,
            description_score=1.0,
            comment_score=1.0,
        )
        assert total == 1.0

    def test_total_similarity_weighted(self, service: SimilarityService) -> None:
        """重み付き総合類似度の計算."""
        # Default weights: tag=0.4, title=0.25, description=0.2, comment=0.15
        total = service.calculate_total_similarity(
            tag_score=1.0,
            title_score=0.0,
            description_score=0.0,
            comment_score=0.0,
        )
        assert abs(total - 0.4) < 0.01  # Only tag contributes

    def test_service_weight_constants(self, service: SimilarityService) -> None:
        """重み定数の合計が1.0."""
        total_weight = (
            service.WEIGHT_TAG
            + service.WEIGHT_TITLE
            + service.WEIGHT_DESCRIPTION
            + service.WEIGHT_COMMENT
        )
        assert abs(total_weight - 1.0) < 0.01


# ============================================================
# Schema Tests
# ============================================================


class TestSimilaritySchemas:
    """Tests for Similarity Schemas."""

    def test_similar_search_request(self) -> None:
        """類似検索リクエスト."""
        media_id = uuid.uuid4()
        data = SimilarSearchRequest(
            media_id=media_id,
            limit=10,
            min_score=0.5,
        )
        assert data.media_id == media_id
        assert data.limit == 10
        assert data.min_score == 0.5

    def test_similar_search_request_defaults(self) -> None:
        """デフォルト値での類似検索リクエスト."""
        data = SimilarSearchRequest()
        assert data.limit == 10
        assert data.min_score == 0.1

    def test_similar_search_request_with_tags(self) -> None:
        """タグ指定での類似検索リクエスト."""
        data = SimilarSearchRequest(
            tags=["風景", "山"],
            limit=5,
        )
        assert data.tags == ["風景", "山"]
        assert data.media_id is None

    def test_similarity_score_response(self) -> None:
        """類似度スコアレスポンス."""
        data = SimilarityScoreResponse(
            media_id=uuid.uuid4(),
            total_score=0.85,
            tag_score=0.8,
            title_score=0.9,
            description_score=0.7,
            comment_score=0.6,
        )
        assert data.total_score == 0.85

    def test_similar_media_response(self) -> None:
        """類似メディアレスポンス."""
        score = SimilarityScoreResponse(
            media_id=uuid.uuid4(),
            total_score=0.85,
            tag_score=0.8,
            title_score=0.9,
            description_score=0.7,
            comment_score=0.6,
        )
        data = SimilarMediaResponse(
            id=uuid.uuid4(),
            title="類似画像",
            thumbnail_path="/thumbnails/test.jpg",
            type="image",
            similarity=score,
        )
        assert data.similarity.total_score == 0.85

    def test_similar_media_list_response(self) -> None:
        """類似メディアリストレスポンス."""
        score = SimilarityScoreResponse(
            media_id=uuid.uuid4(),
            total_score=0.9,
            tag_score=0.8,
            title_score=0.9,
            description_score=0.8,
            comment_score=0.7,
        )
        items = [
            SimilarMediaResponse(
                id=uuid.uuid4(),
                title="Result 1",
                type="image",
                similarity=score,
            ),
        ]
        data = SimilarMediaListResponse(
            source_media_id=uuid.uuid4(),
            items=items,
            total=1,
        )
        assert data.total == 1
        assert len(data.items) == 1

    def test_similarity_weights_response(self) -> None:
        """類似度重みレスポンス."""
        data = SimilarityWeightsResponse(
            tag=0.4,
            title=0.25,
            description=0.2,
            comment=0.15,
        )
        # Weights should sum to 1.0
        total = data.tag + data.title + data.description + data.comment
        assert abs(total - 1.0) < 0.01

    def test_text_similarity_request(self) -> None:
        """テキスト類似度リクエスト."""
        data = TextSimilarityRequest(
            text_a="テスト文字列1",
            text_b="テスト文字列2",
        )
        assert data.text_a == "テスト文字列1"
        assert data.text_b == "テスト文字列2"

    def test_text_similarity_response(self) -> None:
        """テキスト類似度レスポンス."""
        data = TextSimilarityResponse(
            jaccard_similarity=0.5,
            levenshtein_similarity=0.8,
            keywords_a=["テスト", "文字列"],
            keywords_b=["テスト", "サンプル"],
            common_keywords=["テスト"],
        )
        assert data.jaccard_similarity == 0.5
        assert len(data.common_keywords) == 1


# ============================================================
# SimilarityScore Dataclass Tests
# ============================================================


class TestSimilarityScore:
    """Tests for SimilarityScore dataclass."""

    def test_similarity_score_creation(self) -> None:
        """SimilarityScoreの作成テスト."""
        media_id = uuid.uuid4()
        score = SimilarityScore(
            media_id=media_id,
            total_score=0.85,
            tag_score=0.8,
            title_score=0.9,
            description_score=0.7,
            comment_score=0.6,
        )
        assert score.media_id == media_id
        assert score.total_score == 0.85
        assert score.tag_score == 0.8
