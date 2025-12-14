"""
YouTube Integration Tests.

YouTube連携関連のテストケースを定義する（担当C）。
"""

import uuid
from typing import Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.youtube_service import YouTubeService, YouTubeVideoInfo
from app.schemas.youtube import (
    YouTubePreviewRequest,
    YouTubeRegisterRequest,
    YouTubeVideoInfoResponse,
)
from app.exceptions import ValidationError


# ============================================================
# YouTube Service Tests
# ============================================================


class TestYouTubeService:
    """Tests for YouTubeService."""

    @pytest.fixture
    def service(self) -> YouTubeService:
        """Create service instance."""
        return YouTubeService()

    # ---------------------------------------------------------
    # URL Parsing Tests
    # ---------------------------------------------------------

    def test_extract_video_id_standard_url(self, service: YouTubeService) -> None:
        """標準的なYouTube URLからの動画ID抽出."""
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        video_id = service.extract_video_id(url)
        assert video_id == "dQw4w9WgXcQ"

    def test_extract_video_id_short_url(self, service: YouTubeService) -> None:
        """短縮URL（youtu.be）からの動画ID抽出."""
        url = "https://youtu.be/dQw4w9WgXcQ"
        video_id = service.extract_video_id(url)
        assert video_id == "dQw4w9WgXcQ"

    def test_extract_video_id_embed_url(self, service: YouTubeService) -> None:
        """埋め込みURLからの動画ID抽出."""
        url = "https://www.youtube.com/embed/dQw4w9WgXcQ"
        video_id = service.extract_video_id(url)
        assert video_id == "dQw4w9WgXcQ"

    def test_extract_video_id_shorts_url(self, service: YouTubeService) -> None:
        """Shorts URLからの動画ID抽出."""
        url = "https://www.youtube.com/shorts/dQw4w9WgXcQ"
        video_id = service.extract_video_id(url)
        assert video_id == "dQw4w9WgXcQ"

    def test_extract_video_id_with_params(self, service: YouTubeService) -> None:
        """追加パラメータ付きURLからの動画ID抽出."""
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=120s&list=PLtest"
        video_id = service.extract_video_id(url)
        assert video_id == "dQw4w9WgXcQ"

    def test_extract_video_id_invalid_url(self, service: YouTubeService) -> None:
        """無効なURLでValidationErrorを発生."""
        url = "https://example.com/video"
        with pytest.raises(ValidationError):
            service.extract_video_id(url)

    def test_extract_video_id_empty_string(self, service: YouTubeService) -> None:
        """空文字でValidationErrorを発生."""
        with pytest.raises(ValidationError):
            service.extract_video_id("")

    def test_extract_video_id_malformed_url(self, service: YouTubeService) -> None:
        """不正なURLでValidationErrorを発生."""
        url = "not a url"
        with pytest.raises(ValidationError):
            service.extract_video_id(url)

    # ---------------------------------------------------------
    # Thumbnail URL Tests
    # ---------------------------------------------------------

    def test_get_thumbnail_url_default(self, service: YouTubeService) -> None:
        """デフォルトサムネイルURL取得."""
        video_id = "dQw4w9WgXcQ"
        thumbnail = service.get_thumbnail_url(video_id)
        assert "dQw4w9WgXcQ" in thumbnail
        assert "youtube" in thumbnail.lower() or "ytimg" in thumbnail.lower()

    def test_get_thumbnail_url_with_quality(self, service: YouTubeService) -> None:
        """品質指定サムネイルURL取得."""
        video_id = "dQw4w9WgXcQ"
        thumbnail = service.get_thumbnail_url(video_id, quality="hqdefault")
        assert "dQw4w9WgXcQ" in thumbnail
        assert "hqdefault" in thumbnail

    # ---------------------------------------------------------
    # Embed URL Tests
    # ---------------------------------------------------------

    def test_get_embed_url(self, service: YouTubeService) -> None:
        """埋め込みURL取得."""
        video_id = "dQw4w9WgXcQ"
        embed_url = service.get_embed_url(video_id)
        assert embed_url == "https://www.youtube.com/embed/dQw4w9WgXcQ"

    # ---------------------------------------------------------
    # Watch URL Tests
    # ---------------------------------------------------------

    def test_get_watch_url(self, service: YouTubeService) -> None:
        """視聴URL取得."""
        video_id = "dQw4w9WgXcQ"
        watch_url = service.get_watch_url(video_id)
        assert watch_url == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

    # ---------------------------------------------------------
    # Video Info Tests (with mocking)
    # ---------------------------------------------------------

    @pytest.mark.asyncio
    async def test_get_video_info_success(self, service: YouTubeService) -> None:
        """動画情報取得成功テスト."""
        video_id = "dQw4w9WgXcQ"

        with patch.object(
            service, "_get_video_info_basic", new_callable=AsyncMock
        ) as mock_fetch:
            mock_fetch.return_value = YouTubeVideoInfo(
                video_id=video_id,
                title="Test Video Title",
                description="Test description",
                thumbnail_url="https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
                channel_title="Test Channel",
                published_at=None,
                duration=None,
            )

            # Mock api_key to None to use basic method
            service.api_key = None
            result = await service.get_video_info(video_id)

            assert result is not None
            assert result.video_id == video_id
            assert result.title == "Test Video Title"


# ============================================================
# Schema Tests
# ============================================================


class TestYouTubeSchemas:
    """Tests for YouTube Schemas."""

    def test_preview_request_valid(self) -> None:
        """有効なプレビューリクエスト."""
        data = YouTubePreviewRequest(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        assert data.url == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

    def test_preview_request_empty_url(self) -> None:
        """空のURLでエラー."""
        with pytest.raises(ValueError):
            YouTubePreviewRequest(url="")

    def test_register_request_valid(self) -> None:
        """有効な登録リクエスト."""
        data = YouTubeRegisterRequest(
            url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            title="カスタムタイトル",
            description="動画の説明",
        )
        assert data.url == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        assert data.title == "カスタムタイトル"

    def test_register_request_minimal(self) -> None:
        """最小限の登録リクエスト."""
        data = YouTubeRegisterRequest(url="https://youtu.be/dQw4w9WgXcQ")
        assert data.title is None
        assert data.description is None

    def test_video_info_response(self) -> None:
        """動画情報レスポンス."""
        data = YouTubeVideoInfoResponse(
            video_id="dQw4w9WgXcQ",
            title="Test Video",
            thumbnail_url="https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
            embed_url="https://www.youtube.com/embed/dQw4w9WgXcQ",
            watch_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        )
        assert data.video_id == "dQw4w9WgXcQ"
        assert data.title == "Test Video"


# ============================================================
# YouTubeVideoInfo Dataclass Tests
# ============================================================


class TestYouTubeVideoInfo:
    """Tests for YouTubeVideoInfo dataclass."""

    def test_video_info_creation(self) -> None:
        """YouTubeVideoInfoの作成テスト."""
        info = YouTubeVideoInfo(
            video_id="dQw4w9WgXcQ",
            title="Test Video",
            description="Test description",
            thumbnail_url="https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
            channel_title="Test Channel",
            published_at="2021-01-01T00:00:00Z",
            duration="PT3M30S",
        )
        assert info.video_id == "dQw4w9WgXcQ"
        assert info.title == "Test Video"
        assert info.channel_title == "Test Channel"

    def test_video_info_minimal(self) -> None:
        """最小限のYouTubeVideoInfo作成テスト."""
        info = YouTubeVideoInfo(
            video_id="dQw4w9WgXcQ",
            title="Test Video",
            description=None,
            thumbnail_url="https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
            channel_title=None,
            published_at=None,
            duration=None,
        )
        assert info.video_id == "dQw4w9WgXcQ"
        assert info.description is None


# ============================================================
# Integration Tests
# ============================================================


class TestYouTubeIntegration:
    """Integration tests for YouTube service."""

    @pytest.fixture
    def service(self) -> YouTubeService:
        """Create service instance."""
        return YouTubeService()

    def test_preview_flow(self, service: YouTubeService) -> None:
        """プレビュー処理フロー."""
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

        # Extract video ID
        video_id = service.extract_video_id(url)
        assert video_id == "dQw4w9WgXcQ"

        # Get thumbnail
        thumbnail = service.get_thumbnail_url(video_id)
        assert "dQw4w9WgXcQ" in thumbnail

        # Get embed URL
        embed_url = service.get_embed_url(video_id)
        assert "embed" in embed_url

    def test_register_flow(self, service: YouTubeService) -> None:
        """登録処理フロー."""
        url = "https://youtu.be/dQw4w9WgXcQ"

        # Extract video ID (this raises ValidationError for invalid URLs)
        video_id = service.extract_video_id(url)
        assert video_id is not None

        # Get URLs for storage
        embed_url = service.get_embed_url(video_id)
        watch_url = service.get_watch_url(video_id)
        thumbnail = service.get_thumbnail_url(video_id)

        assert all([embed_url, watch_url, thumbnail])
