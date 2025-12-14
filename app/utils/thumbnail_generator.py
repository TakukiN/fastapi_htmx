"""
Thumbnail Generator Utility.

画像・動画からサムネイルを生成するユーティリティ。
"""

import hashlib
import os
from pathlib import Path
from typing import Optional, Tuple

from app.config import settings
from app.utils.file_handler import get_media_type, is_image, is_video


# Default thumbnail settings
DEFAULT_THUMBNAIL_SIZE = (320, 240)
THUMBNAIL_QUALITY = 85
THUMBNAIL_FORMAT = "JPEG"
THUMBNAIL_EXTENSION = ".jpg"


def get_thumbnail_path(
    source_path: str,
    thumbnail_dir: Optional[str] = None,
) -> str:
    """
    Generate thumbnail file path based on source file.

    Creates a unique thumbnail path using hash of source path.

    Args:
        source_path: Path to source media file.
        thumbnail_dir: Directory for thumbnails.
            Defaults to settings.UPLOAD_DIR/thumbnails.

    Returns:
        Path where thumbnail should be saved.
    """
    if thumbnail_dir is None:
        thumbnail_dir = os.path.join(settings.UPLOAD_DIR, "thumbnails")

    # Create hash of source path for unique filename
    path_hash = hashlib.md5(source_path.encode()).hexdigest()

    # Use first 2 chars as subdirectory for better file distribution
    subdir = path_hash[:2]

    thumbnail_filename = f"{path_hash}{THUMBNAIL_EXTENSION}"
    return os.path.join(thumbnail_dir, subdir, thumbnail_filename)


def ensure_thumbnail_directory(thumbnail_path: str) -> bool:
    """
    Ensure thumbnail directory exists.

    Args:
        thumbnail_path: Full path to thumbnail file.

    Returns:
        True if directory exists or was created, False on error.
    """
    try:
        directory = os.path.dirname(thumbnail_path)
        os.makedirs(directory, exist_ok=True)
        return True
    except OSError:
        return False


def generate_image_thumbnail(
    source_path: str,
    thumbnail_path: Optional[str] = None,
    size: Tuple[int, int] = DEFAULT_THUMBNAIL_SIZE,
    quality: int = THUMBNAIL_QUALITY,
) -> Optional[str]:
    """
    Generate thumbnail from image file.

    Args:
        source_path: Path to source image.
        thumbnail_path: Path for thumbnail output.
            If None, auto-generated from source path.
        size: Thumbnail dimensions (width, height).
        quality: JPEG quality (1-100).

    Returns:
        Path to generated thumbnail, or None on error.
    """
    try:
        from PIL import Image

        if not is_image(source_path):
            return None

        if thumbnail_path is None:
            thumbnail_path = get_thumbnail_path(source_path)

        if not ensure_thumbnail_directory(thumbnail_path):
            return None

        with Image.open(source_path) as img:
            # Convert to RGB if necessary (for PNG with alpha, etc.)
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")

            # Create thumbnail maintaining aspect ratio
            img.thumbnail(size, Image.Resampling.LANCZOS)

            # Save thumbnail
            img.save(thumbnail_path, THUMBNAIL_FORMAT, quality=quality, optimize=True)

        return thumbnail_path

    except ImportError:
        # PIL not installed
        return None
    except Exception:
        return None


def generate_video_thumbnail(
    source_path: str,
    thumbnail_path: Optional[str] = None,
    size: Tuple[int, int] = DEFAULT_THUMBNAIL_SIZE,
    timestamp: float = 1.0,
) -> Optional[str]:
    """
    Generate thumbnail from video file.

    Extracts a frame from the video at the specified timestamp.

    Args:
        source_path: Path to source video.
        thumbnail_path: Path for thumbnail output.
            If None, auto-generated from source path.
        size: Thumbnail dimensions (width, height).
        timestamp: Time in seconds to extract frame from.

    Returns:
        Path to generated thumbnail, or None on error.
    """
    try:
        import cv2
        from PIL import Image

        if not is_video(source_path):
            return None

        if thumbnail_path is None:
            thumbnail_path = get_thumbnail_path(source_path)

        if not ensure_thumbnail_directory(thumbnail_path):
            return None

        # Open video
        cap = cv2.VideoCapture(source_path)
        if not cap.isOpened():
            return None

        try:
            # Get video properties
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

            # Calculate frame number for timestamp
            frame_number = int(timestamp * fps)

            # Ensure frame number is valid
            if frame_number >= total_frames:
                frame_number = min(int(total_frames * 0.1), total_frames - 1)

            # Seek to frame
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)

            # Read frame
            ret, frame = cap.read()
            if not ret:
                # Try first frame if specified frame fails
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = cap.read()
                if not ret:
                    return None

            # Convert BGR to RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Convert to PIL Image
            img = Image.fromarray(frame_rgb)

            # Create thumbnail
            img.thumbnail(size, Image.Resampling.LANCZOS)

            # Save
            img.save(thumbnail_path, THUMBNAIL_FORMAT, quality=THUMBNAIL_QUALITY, optimize=True)

            return thumbnail_path

        finally:
            cap.release()

    except ImportError:
        # cv2 or PIL not installed
        return None
    except Exception:
        return None


def generate_thumbnail(
    source_path: str,
    thumbnail_path: Optional[str] = None,
    size: Tuple[int, int] = DEFAULT_THUMBNAIL_SIZE,
) -> Optional[str]:
    """
    Generate thumbnail from any supported media file.

    Automatically detects media type and uses appropriate method.

    Args:
        source_path: Path to source media file.
        thumbnail_path: Path for thumbnail output.
            If None, auto-generated from source path.
        size: Thumbnail dimensions (width, height).

    Returns:
        Path to generated thumbnail, or None on error.
    """
    media_type = get_media_type(source_path)

    if media_type == "image":
        return generate_image_thumbnail(source_path, thumbnail_path, size)
    elif media_type == "video":
        return generate_video_thumbnail(source_path, thumbnail_path, size)
    else:
        return None


def thumbnail_exists(source_path: str) -> bool:
    """
    Check if thumbnail already exists for source file.

    Args:
        source_path: Path to source media file.

    Returns:
        True if thumbnail exists, False otherwise.
    """
    thumbnail_path = get_thumbnail_path(source_path)
    return Path(thumbnail_path).exists()


def get_existing_thumbnail(source_path: str) -> Optional[str]:
    """
    Get existing thumbnail path if it exists.

    Args:
        source_path: Path to source media file.

    Returns:
        Thumbnail path if exists, None otherwise.
    """
    thumbnail_path = get_thumbnail_path(source_path)
    if Path(thumbnail_path).exists():
        return thumbnail_path
    return None


def delete_thumbnail(source_path: str) -> bool:
    """
    Delete thumbnail for source file.

    Args:
        source_path: Path to source media file.

    Returns:
        True if deleted or doesn't exist, False on error.
    """
    try:
        thumbnail_path = get_thumbnail_path(source_path)
        path = Path(thumbnail_path)
        if path.exists():
            path.unlink()
        return True
    except OSError:
        return False
