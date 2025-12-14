"""
YouTube Service.

YouTube連携のビジネスロジックを提供するサービスクラス。
"""

import re
from dataclasses import dataclass
from typing import Optional
from urllib.parse import parse_qs, urlparse

from app.config import settings
from app.exceptions import ValidationError
from app.utils.http_client import HttpClient


@dataclass
class YouTubeVideoInfo:
    """YouTube動画情報を保持するデータクラス。"""

    video_id: str
    title: str
    description: Optional[str]
    thumbnail_url: str
    channel_title: Optional[str]
    published_at: Optional[str]
    duration: Optional[str]


class YouTubeService:
    """
    Service for YouTube integration.

    Provides methods for extracting video info from YouTube URLs.
    """

    # YouTube URL patterns
    YOUTUBE_URL_PATTERNS = [
        # Standard YouTube URLs
        r"(?:https?://)?(?:www\.)?youtube\.com/watch\?v=([a-zA-Z0-9_-]{11})",
        # Short YouTube URLs
        r"(?:https?://)?youtu\.be/([a-zA-Z0-9_-]{11})",
        # YouTube embed URLs
        r"(?:https?://)?(?:www\.)?youtube\.com/embed/([a-zA-Z0-9_-]{11})",
        # YouTube shorts
        r"(?:https?://)?(?:www\.)?youtube\.com/shorts/([a-zA-Z0-9_-]{11})",
    ]

    # Thumbnail quality options (in order of preference)
    THUMBNAIL_QUALITIES = [
        "maxresdefault",
        "sddefault",
        "hqdefault",
        "mqdefault",
        "default",
    ]

    def __init__(self) -> None:
        """Initialize YouTubeService."""
        self.api_key = settings.YOUTUBE_API_KEY
        self.http_client = HttpClient()

    def extract_video_id(self, url: str) -> str:
        """
        Extract video ID from YouTube URL.

        Args:
            url: YouTube video URL.

        Returns:
            Video ID string.

        Raises:
            ValidationError: If URL is not a valid YouTube URL.
        """
        # Try regex patterns first
        for pattern in self.YOUTUBE_URL_PATTERNS:
            match = re.search(pattern, url)
            if match:
                return match.group(1)

        # Try parsing URL parameters
        parsed = urlparse(url)
        if "youtube.com" in parsed.netloc or "youtu.be" in parsed.netloc:
            query_params = parse_qs(parsed.query)
            if "v" in query_params:
                video_id = query_params["v"][0]
                if len(video_id) == 11:
                    return video_id

        raise ValidationError("有効なYouTube URLではありません")

    def get_thumbnail_url(self, video_id: str, quality: str = "maxresdefault") -> str:
        """
        Get thumbnail URL for a YouTube video.

        Args:
            video_id: YouTube video ID.
            quality: Thumbnail quality (maxresdefault, sddefault, hqdefault, mqdefault, default).

        Returns:
            Thumbnail URL string.
        """
        return f"https://img.youtube.com/vi/{video_id}/{quality}.jpg"

    def get_embed_url(self, video_id: str) -> str:
        """
        Get embed URL for a YouTube video.

        Args:
            video_id: YouTube video ID.

        Returns:
            Embed URL string.
        """
        return f"https://www.youtube.com/embed/{video_id}"

    def get_watch_url(self, video_id: str) -> str:
        """
        Get standard watch URL for a YouTube video.

        Args:
            video_id: YouTube video ID.

        Returns:
            Watch URL string.
        """
        return f"https://www.youtube.com/watch?v={video_id}"

    async def get_video_info(self, video_id: str) -> YouTubeVideoInfo:
        """
        Get video information from YouTube.

        Uses YouTube Data API if API key is available,
        otherwise returns basic info with thumbnail.

        Args:
            video_id: YouTube video ID.

        Returns:
            YouTubeVideoInfo object.

        Raises:
            ValidationError: If video not found or API error.
        """
        if self.api_key:
            return await self._get_video_info_from_api(video_id)
        else:
            return await self._get_video_info_basic(video_id)

    async def _get_video_info_from_api(self, video_id: str) -> YouTubeVideoInfo:
        """
        Get video information using YouTube Data API.

        Args:
            video_id: YouTube video ID.

        Returns:
            YouTubeVideoInfo object.

        Raises:
            ValidationError: If video not found or API error.
        """
        url = "https://www.googleapis.com/youtube/v3/videos"
        params = {
            "id": video_id,
            "key": self.api_key,
            "part": "snippet,contentDetails",
        }

        try:
            response = await self.http_client.get(url, params=params)

            if not response.get("items"):
                raise ValidationError("YouTube動画が見つかりません")

            item = response["items"][0]
            snippet = item.get("snippet", {})
            content_details = item.get("contentDetails", {})

            # Get best available thumbnail
            thumbnails = snippet.get("thumbnails", {})
            thumbnail_url = self._get_best_thumbnail(thumbnails, video_id)

            return YouTubeVideoInfo(
                video_id=video_id,
                title=snippet.get("title", ""),
                description=snippet.get("description"),
                thumbnail_url=thumbnail_url,
                channel_title=snippet.get("channelTitle"),
                published_at=snippet.get("publishedAt"),
                duration=content_details.get("duration"),
            )
        except Exception as e:
            if "ValidationError" in str(type(e)):
                raise
            raise ValidationError(f"YouTube API エラー: {str(e)}")

    async def _get_video_info_basic(self, video_id: str) -> YouTubeVideoInfo:
        """
        Get basic video information without API key.

        Fetches page and extracts title from HTML.

        Args:
            video_id: YouTube video ID.

        Returns:
            YouTubeVideoInfo object with basic info.
        """
        # Try to get title from oEmbed (no API key required)
        oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"

        try:
            response = await self.http_client.get(oembed_url)
            title = response.get("title", f"YouTube Video {video_id}")
            author = response.get("author_name")
        except Exception:
            title = f"YouTube Video {video_id}"
            author = None

        return YouTubeVideoInfo(
            video_id=video_id,
            title=title,
            description=None,
            thumbnail_url=self.get_thumbnail_url(video_id, "hqdefault"),
            channel_title=author,
            published_at=None,
            duration=None,
        )

    def _get_best_thumbnail(self, thumbnails: dict, video_id: str) -> str:
        """
        Get best available thumbnail URL.

        Args:
            thumbnails: Dictionary of thumbnail options from API.
            video_id: Video ID for fallback URL.

        Returns:
            Thumbnail URL string.
        """
        for quality in self.THUMBNAIL_QUALITIES:
            if quality in thumbnails:
                return thumbnails[quality].get("url", "")

        # Fallback to direct URL construction
        return self.get_thumbnail_url(video_id, "hqdefault")

    async def validate_video_exists(self, video_id: str) -> bool:
        """
        Check if a YouTube video exists and is accessible.

        Args:
            video_id: YouTube video ID.

        Returns:
            True if video exists and is accessible.
        """
        oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"

        try:
            await self.http_client.get(oembed_url)
            return True
        except Exception:
            return False

    def parse_duration(self, duration: str) -> int:
        """
        Parse ISO 8601 duration string to seconds.

        Args:
            duration: ISO 8601 duration string (e.g., "PT1H2M3S").

        Returns:
            Duration in seconds.
        """
        if not duration:
            return 0

        pattern = r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?"
        match = re.match(pattern, duration)

        if not match:
            return 0

        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)

        return hours * 3600 + minutes * 60 + seconds

    def format_duration(self, seconds: int) -> str:
        """
        Format seconds to human-readable duration.

        Args:
            seconds: Duration in seconds.

        Returns:
            Formatted duration string (e.g., "1:02:03" or "2:30").
        """
        if seconds <= 0:
            return "0:00"

        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60

        if hours > 0:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes}:{secs:02d}"
