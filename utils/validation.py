"""Input validation utilities."""
from pathlib import Path
from utils.config import SUPPORTED_FORMATS, MAX_VIDEO_DURATION


def validate_video_file(path: Path) -> tuple[bool, str]:
    if not path.exists():
        return False, f"File not found: {path}"
    if path.suffix.lower() not in SUPPORTED_FORMATS:
        return False, f"Unsupported format '{path.suffix}'. Supported: {', '.join(SUPPORTED_FORMATS)}"
    if path.stat().st_size == 0:
        return False, "File is empty"
    return True, ""


def validate_timestamps(start: float, end: float, duration: float) -> tuple[bool, str]:
    if start < 0:
        return False, "Start time cannot be negative"
    if end <= start:
        return False, "End time must be greater than start time"
    if end > duration:
        return False, f"End time {end:.2f}s exceeds video duration {duration:.2f}s"
    if (end - start) < 5:
        return False, "Clip must be at least 5 seconds long"
    return True, ""


def sanitize_filename(name: str) -> str:
    """Remove characters not safe for filenames."""
    keep = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_ ")
    result = "".join(c if c in keep else "_" for c in name)
    return result[:80].strip("_ ")
