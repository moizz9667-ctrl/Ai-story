"""Render clips with TikTok formatting and subtitles."""
from pathlib import Path
from typing import Callable
from utils.ffmpeg_utils import cut_clip, convert_to_tiktok
from utils.config import TEMP_DIR
from utils.logging import get_logger

log = get_logger("video_renderer")


def render_clip(
    source_video: Path,
    clip_start: float,
    clip_end: float,
    output_path: Path,
    layout: str = "blur_bg",
    subtitle_path: Path = None,
    progress_cb: Callable[[int, str], None] = None,
) -> Path:
    """Cut clip and convert to TikTok 9:16 format."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Temp raw cut
    temp_cut = output_path.parent / f"_tmp_{output_path.name}"

    if progress_cb:
        progress_cb(10, "Cutting clip…")

    cut_clip(source_video, temp_cut, clip_start, clip_end)

    if progress_cb:
        progress_cb(50, "Converting to TikTok format…")

    try:
        convert_to_tiktok(temp_cut, output_path, layout=layout, subtitle_path=subtitle_path)
    finally:
        if temp_cut.exists():
            temp_cut.unlink()

    if progress_cb:
        progress_cb(100, "Clip rendered")

    log.info("Rendered: %s", output_path.name)
    return output_path
