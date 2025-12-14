"""
BLIP2 Integration Tests.

BLIP2連携（AI画像キャプション生成）関連のテストケースを定義する（担当C）。
"""

import uuid
from typing import Optional, List
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.blip2_service import BLIP2Service, CaptionResult
from app.schemas.blip2 import (
    AutoTagRequest,
    AutoTagResponse,
    BatchAutoTagRequest,
    BatchAutoTagResponse,
    CaptionGenerateRequest,
    CaptionGenerateResponse,
    BLIP2StatusResponse,
)


# ============================================================
# BLIP2 Service Tests
# ============================================================


class TestBLIP2Service:
    """Tests for BLIP2Service."""

    @pytest.fixture
    def service(self) -> BLIP2Service:
        """Create service instance (no session needed)."""
        return BLIP2Service()

    # ---------------------------------------------------------
    # Tag Extraction Tests
    # ---------------------------------------------------------

    def test_extract_tags_from_caption(self, service: BLIP2Service) -> None:
        """キャプションからのタグ抽出."""
        caption = "a person standing in front of a building with trees"

        tags = service._extract_tags_from_caption(caption)

        assert isinstance(tags, list)
        # Should extract meaningful words, filter stopwords
        assert len(tags) > 0
        # Common words should be filtered
        assert "a" not in tags
        assert "in" not in tags
        assert "of" not in tags

    def test_extract_tags_from_caption_empty(self, service: BLIP2Service) -> None:
        """空のキャプションからのタグ抽出."""
        caption = ""

        tags = service._extract_tags_from_caption(caption)

        assert tags == []

    def test_extract_tags_with_mapping(self, service: BLIP2Service) -> None:
        """タグマッピングの適用確認."""
        caption = "a person walking with a dog in the park"

        tags = service._extract_tags_from_caption(caption)

        # Check that tags are extracted (may be mapped to Japanese)
        assert isinstance(tags, list)

    # ---------------------------------------------------------
    # Service Status Tests
    # ---------------------------------------------------------

    def test_service_enabled_attribute(self, service: BLIP2Service) -> None:
        """サービス有効属性の確認."""
        # The enabled attribute should exist
        assert hasattr(service, "enabled")
        assert isinstance(service.enabled, bool)

    def test_service_model_loaded_attribute(self, service: BLIP2Service) -> None:
        """モデルロード状態属性の確認."""
        # Model should not be loaded initially
        assert hasattr(service, "_model_loaded")
        assert service._model_loaded is False


# ============================================================
# Schema Tests
# ============================================================


class TestBLIP2Schemas:
    """Tests for BLIP2 Schemas."""

    def test_auto_tag_request(self) -> None:
        """自動タグリクエスト."""
        data = AutoTagRequest(
            apply_tags=True,
            overwrite=False,
        )
        assert data.apply_tags is True
        assert data.overwrite is False

    def test_auto_tag_request_defaults(self) -> None:
        """デフォルト値での自動タグリクエスト."""
        data = AutoTagRequest()
        assert data.apply_tags is True
        assert data.overwrite is False

    def test_auto_tag_response(self) -> None:
        """自動タグレスポンス."""
        media_id = uuid.uuid4()
        data = AutoTagResponse(
            media_id=media_id,
            caption="A person walking in the park",
            suggested_tags=["人物", "公園", "散歩"],
            applied_tags=["人物", "公園"],
            existing_tags=["風景"],
            model="blip2",
            success=True,
        )
        assert len(data.suggested_tags) == 3
        assert data.success is True

    def test_batch_auto_tag_request(self) -> None:
        """バッチタグリクエスト."""
        media_ids = [uuid.uuid4(), uuid.uuid4()]
        data = BatchAutoTagRequest(
            media_ids=media_ids,
            apply_tags=False,
        )
        assert len(data.media_ids) == 2
        assert data.apply_tags is False

    def test_batch_auto_tag_response(self) -> None:
        """バッチタグレスポンス."""
        results = [
            AutoTagResponse(
                media_id=uuid.uuid4(),
                caption="Caption 1",
                suggested_tags=["tag1"],
                applied_tags=[],
                existing_tags=[],
                model="blip2",
                success=True,
            ),
        ]
        data = BatchAutoTagResponse(
            total=1,
            success_count=1,
            error_count=0,
            results=results,
        )
        assert data.total == 1
        assert data.success_count == 1

    def test_caption_generate_request(self) -> None:
        """キャプション生成リクエスト."""
        data = CaptionGenerateRequest(
            image_path="/data/images/test.jpg",
        )
        assert data.image_path == "/data/images/test.jpg"

    def test_caption_generate_response(self) -> None:
        """キャプション生成レスポンス."""
        data = CaptionGenerateResponse(
            caption="A beautiful sunset",
            tags=["sunset", "sky"],
            tag_count=2,
            model="blip2",
            enabled=True,
        )
        assert data.caption == "A beautiful sunset"
        assert data.tag_count == 2

    def test_blip2_status_response(self) -> None:
        """BLIP2ステータスレスポンス."""
        data = BLIP2StatusResponse(
            enabled=True,
            model_name="Salesforce/blip2-opt-2.7b",
            device="cpu",
            model_loaded=False,
        )
        assert data.enabled is True
        assert data.model_loaded is False


# ============================================================
# Caption Result Tests
# ============================================================


class TestCaptionResult:
    """Tests for CaptionResult dataclass."""

    def test_caption_result_creation(self) -> None:
        """CaptionResultの作成テスト."""
        result = CaptionResult(
            caption="A test caption",
            tags=["test", "caption"],
            confidence=0.95,
        )
        assert result.caption == "A test caption"
        assert len(result.tags) == 2
        assert result.confidence == 0.95

    def test_caption_result_without_confidence(self) -> None:
        """信頼度なしのCaptionResult作成テスト."""
        result = CaptionResult(
            caption="A test caption",
            tags=["test"],
        )
        assert result.caption == "A test caption"
        assert result.confidence is None
