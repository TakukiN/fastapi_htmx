"""
Metadata Extractor Utility.

画像・動画からEXIF等のメタデータを抽出するユーティリティ。
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from app.utils.file_handler import get_media_type, is_image, is_video


@dataclass
class MediaMetadata:
    """
    Container for extracted media metadata.

    Attributes:
        shot_at: Date/time when media was captured.
        width: Media width in pixels.
        height: Media height in pixels.
        duration: Duration in seconds (video only).
        camera_make: Camera manufacturer.
        camera_model: Camera model name.
        gps_latitude: GPS latitude.
        gps_longitude: GPS longitude.
        orientation: Image orientation (EXIF).
        file_size: File size in bytes.
        mime_type: MIME type of the file.
        raw_exif: Raw EXIF data dictionary.
    """

    shot_at: Optional[datetime] = None
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[float] = None
    camera_make: Optional[str] = None
    camera_model: Optional[str] = None
    gps_latitude: Optional[float] = None
    gps_longitude: Optional[float] = None
    orientation: Optional[int] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    raw_exif: Optional[Dict[str, Any]] = None


def extract_image_metadata(file_path: str) -> Optional[MediaMetadata]:
    """
    Extract metadata from image file.

    Uses PIL/Pillow to extract EXIF data.

    Args:
        file_path: Path to image file.

    Returns:
        MediaMetadata object, or None on error.
    """
    try:
        from PIL import Image
        from PIL.ExifTags import TAGS, GPSTAGS

        if not is_image(file_path):
            return None

        path = Path(file_path)
        if not path.exists():
            return None

        metadata = MediaMetadata()
        metadata.file_size = path.stat().st_size

        with Image.open(file_path) as img:
            metadata.width = img.width
            metadata.height = img.height
            metadata.mime_type = Image.MIME.get(img.format, "image/unknown")

            # Extract EXIF data
            exif_data = img._getexif()
            if exif_data:
                raw_exif = {}
                for tag_id, value in exif_data.items():
                    tag = TAGS.get(tag_id, tag_id)
                    raw_exif[tag] = value

                metadata.raw_exif = raw_exif

                # Extract specific fields
                # Shot date/time
                if "DateTimeOriginal" in raw_exif:
                    try:
                        dt_str = raw_exif["DateTimeOriginal"]
                        metadata.shot_at = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
                    except (ValueError, TypeError):
                        pass
                elif "DateTime" in raw_exif:
                    try:
                        dt_str = raw_exif["DateTime"]
                        metadata.shot_at = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
                    except (ValueError, TypeError):
                        pass

                # Camera info
                if "Make" in raw_exif:
                    metadata.camera_make = str(raw_exif["Make"]).strip()
                if "Model" in raw_exif:
                    metadata.camera_model = str(raw_exif["Model"]).strip()

                # Orientation
                if "Orientation" in raw_exif:
                    metadata.orientation = int(raw_exif["Orientation"])

                # GPS data
                if "GPSInfo" in raw_exif:
                    gps_info = raw_exif["GPSInfo"]
                    gps_data = {}
                    for key in gps_info.keys():
                        gps_tag = GPSTAGS.get(key, key)
                        gps_data[gps_tag] = gps_info[key]

                    # Parse GPS coordinates
                    lat = _parse_gps_coordinate(
                        gps_data.get("GPSLatitude"),
                        gps_data.get("GPSLatitudeRef"),
                    )
                    lon = _parse_gps_coordinate(
                        gps_data.get("GPSLongitude"),
                        gps_data.get("GPSLongitudeRef"),
                    )
                    if lat is not None:
                        metadata.gps_latitude = lat
                    if lon is not None:
                        metadata.gps_longitude = lon

        return metadata

    except ImportError:
        # PIL not installed
        return None
    except Exception:
        return None


def _parse_gps_coordinate(
    coord: Optional[tuple],
    ref: Optional[str],
) -> Optional[float]:
    """
    Parse GPS coordinate from EXIF format.

    Args:
        coord: Tuple of (degrees, minutes, seconds).
        ref: Reference direction (N/S/E/W).

    Returns:
        Decimal coordinate, or None if invalid.
    """
    if coord is None or ref is None:
        return None

    try:
        degrees = float(coord[0])
        minutes = float(coord[1])
        seconds = float(coord[2])

        decimal = degrees + (minutes / 60.0) + (seconds / 3600.0)

        if ref in ("S", "W"):
            decimal = -decimal

        return decimal
    except (IndexError, TypeError, ValueError):
        return None


def extract_video_metadata(file_path: str) -> Optional[MediaMetadata]:
    """
    Extract metadata from video file.

    Uses OpenCV to extract video properties.

    Args:
        file_path: Path to video file.

    Returns:
        MediaMetadata object, or None on error.
    """
    try:
        import cv2

        if not is_video(file_path):
            return None

        path = Path(file_path)
        if not path.exists():
            return None

        metadata = MediaMetadata()
        metadata.file_size = path.stat().st_size

        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            return None

        try:
            # Get video properties
            metadata.width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            metadata.height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)

            if fps > 0 and frame_count > 0:
                metadata.duration = frame_count / fps

            # Determine MIME type from extension
            ext = path.suffix.lower()
            mime_types = {
                ".mp4": "video/mp4",
                ".mov": "video/quicktime",
                ".avi": "video/x-msvideo",
                ".webm": "video/webm",
            }
            metadata.mime_type = mime_types.get(ext, "video/unknown")

            # Try to get creation date from file stats
            stat = path.stat()
            # Use modification time as fallback for shot_at
            metadata.shot_at = datetime.fromtimestamp(stat.st_mtime)

        finally:
            cap.release()

        return metadata

    except ImportError:
        # cv2 not installed
        return None
    except Exception:
        return None


def extract_metadata(file_path: str) -> Optional[MediaMetadata]:
    """
    Extract metadata from any supported media file.

    Automatically detects media type and uses appropriate method.

    Args:
        file_path: Path to media file.

    Returns:
        MediaMetadata object, or None on error.
    """
    media_type = get_media_type(file_path)

    if media_type == "image":
        return extract_image_metadata(file_path)
    elif media_type == "video":
        return extract_video_metadata(file_path)
    else:
        return None


def get_shot_datetime(file_path: str) -> Optional[datetime]:
    """
    Get shot date/time from media file.

    Convenience function to extract just the shot timestamp.

    Args:
        file_path: Path to media file.

    Returns:
        Shot datetime, or None if not available.
    """
    metadata = extract_metadata(file_path)
    if metadata:
        return metadata.shot_at
    return None


def get_media_dimensions(file_path: str) -> Optional[tuple[int, int]]:
    """
    Get media dimensions (width, height).

    Convenience function to extract just dimensions.

    Args:
        file_path: Path to media file.

    Returns:
        Tuple of (width, height), or None if not available.
    """
    metadata = extract_metadata(file_path)
    if metadata and metadata.width and metadata.height:
        return (metadata.width, metadata.height)
    return None


def get_video_duration(file_path: str) -> Optional[float]:
    """
    Get video duration in seconds.

    Args:
        file_path: Path to video file.

    Returns:
        Duration in seconds, or None if not a video or error.
    """
    if not is_video(file_path):
        return None

    metadata = extract_video_metadata(file_path)
    if metadata:
        return metadata.duration
    return None
