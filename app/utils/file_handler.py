"""
File Handler Utility.

ファイルパスの検証とメディアタイプ判定を行うユーティリティ。
"""

import os
from pathlib import Path
from typing import Optional

from app.config import settings


# Allowed file extensions
ALLOWED_IMAGE_EXTENSIONS = set(settings.ALLOWED_IMAGE_EXTENSIONS)
ALLOWED_VIDEO_EXTENSIONS = set(settings.ALLOWED_VIDEO_EXTENSIONS)
ALLOWED_EXTENSIONS = ALLOWED_IMAGE_EXTENSIONS | ALLOWED_VIDEO_EXTENSIONS


def validate_file_path(
    file_path: str,
    allowed_base_paths: Optional[list[str]] = None,
) -> bool:
    """
    Validate a file path for security and existence.

    Performs:
    - Path traversal attack prevention
    - Base path restriction
    - File existence check
    - Extension validation

    Args:
        file_path: The file path to validate.
        allowed_base_paths: List of allowed base directories.
            If None, allows all paths (use with caution).

    Returns:
        True if the path is valid, False otherwise.
    """
    try:
        # Resolve to absolute path to prevent path traversal
        path = Path(file_path).resolve()

        # Check if path is within allowed base paths
        if allowed_base_paths:
            is_allowed = False
            for base_path in allowed_base_paths:
                base = Path(base_path).resolve()
                try:
                    path.relative_to(base)
                    is_allowed = True
                    break
                except ValueError:
                    continue
            if not is_allowed:
                return False

        # Check if file exists
        if not path.exists():
            return False

        # Check if it's a file (not a directory)
        if not path.is_file():
            return False

        # Check extension
        ext = path.suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            return False

        return True

    except (OSError, ValueError):
        return False


def get_media_type(file_path: str) -> str:
    """
    Determine media type from file path.

    Args:
        file_path: The file path to check.

    Returns:
        Media type string: 'image', 'video', or 'unknown'.
    """
    ext = Path(file_path).suffix.lower()

    if ext in ALLOWED_IMAGE_EXTENSIONS:
        return "image"
    elif ext in ALLOWED_VIDEO_EXTENSIONS:
        return "video"
    else:
        return "unknown"


def is_image(file_path: str) -> bool:
    """
    Check if file is an image.

    Args:
        file_path: The file path to check.

    Returns:
        True if image, False otherwise.
    """
    return get_media_type(file_path) == "image"


def is_video(file_path: str) -> bool:
    """
    Check if file is a video.

    Args:
        file_path: The file path to check.

    Returns:
        True if video, False otherwise.
    """
    return get_media_type(file_path) == "video"


def get_file_extension(file_path: str) -> str:
    """
    Get file extension in lowercase.

    Args:
        file_path: The file path.

    Returns:
        File extension with dot (e.g., '.jpg').
    """
    return Path(file_path).suffix.lower()


def get_file_name(file_path: str) -> str:
    """
    Get file name without directory.

    Args:
        file_path: The file path.

    Returns:
        File name string.
    """
    return Path(file_path).name


def get_file_stem(file_path: str) -> str:
    """
    Get file name without extension.

    Args:
        file_path: The file path.

    Returns:
        File stem string.
    """
    return Path(file_path).stem


def scan_directory(
    directory_path: str,
    recursive: bool = True,
    allowed_base_paths: Optional[list[str]] = None,
) -> list[str]:
    """
    Scan directory for media files.

    Args:
        directory_path: Directory to scan.
        recursive: Whether to scan subdirectories.
        allowed_base_paths: List of allowed base directories for security.

    Returns:
        List of valid file paths found.
    """
    try:
        dir_path = Path(directory_path).resolve()

        # Security check for base paths
        if allowed_base_paths:
            is_allowed = False
            for base_path in allowed_base_paths:
                base = Path(base_path).resolve()
                try:
                    dir_path.relative_to(base)
                    is_allowed = True
                    break
                except ValueError:
                    continue
            if not is_allowed:
                return []

        if not dir_path.exists() or not dir_path.is_dir():
            return []

        found_files = []

        if recursive:
            # Scan recursively
            for ext in ALLOWED_EXTENSIONS:
                pattern = f"**/*{ext}"
                found_files.extend(str(p) for p in dir_path.glob(pattern))
                # Also check uppercase extensions
                found_files.extend(str(p) for p in dir_path.glob(f"**/*{ext.upper()}"))
        else:
            # Scan only current directory
            for ext in ALLOWED_EXTENSIONS:
                pattern = f"*{ext}"
                found_files.extend(str(p) for p in dir_path.glob(pattern))
                found_files.extend(str(p) for p in dir_path.glob(f"*{ext.upper()}"))

        # Remove duplicates and sort
        return sorted(set(found_files))

    except (OSError, ValueError):
        return []


def get_file_size(file_path: str) -> Optional[int]:
    """
    Get file size in bytes.

    Args:
        file_path: The file path.

    Returns:
        File size in bytes, or None if error.
    """
    try:
        return Path(file_path).stat().st_size
    except (OSError, ValueError):
        return None


def is_file_too_large(file_path: str, max_size: Optional[int] = None) -> bool:
    """
    Check if file exceeds size limit.

    Args:
        file_path: The file path.
        max_size: Maximum size in bytes. Defaults to settings.MAX_UPLOAD_SIZE.

    Returns:
        True if file is too large, False otherwise.
    """
    if max_size is None:
        max_size = settings.MAX_UPLOAD_SIZE

    size = get_file_size(file_path)
    if size is None:
        return True  # Can't determine size, consider too large for safety

    return size > max_size


def normalize_path(file_path: str) -> str:
    """
    Normalize file path (resolve and convert to forward slashes).

    Args:
        file_path: The file path to normalize.

    Returns:
        Normalized path string.
    """
    return str(Path(file_path).resolve()).replace("\\", "/")
