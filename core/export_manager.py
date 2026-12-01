"""Export clips to files and ZIP archives."""
import shutil
import zipfile
from pathlib import Path
from typing import Callable
from utils.validation import sanitize_filename
from utils.logging import get_logger

log = get_logger("export_manager")


def export_clip(clip_path: Path, output_dir: Path, clip_title: str, clip_number: int) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_title = sanitize_filename(clip_title)
    filename = f"StoryClip_{clip_number:02d}_{safe_title}.mp4"
    dest = output_dir / filename
    shutil.copy2(clip_path, dest)
    log.info("Exported: %s", dest.name)
    return dest


def export_all_as_zip(clip_paths: list[tuple[Path, str, int]], output_path: Path) -> Path:
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for clip_path, title, number in clip_paths:
            if clip_path and clip_path.exists():
                safe = sanitize_filename(title)
                arcname = f"StoryClip_{number:02d}_{safe}.mp4"
                zf.write(clip_path, arcname)
    log.info("ZIP exported: %s (%d clips)", output_path.name, len(clip_paths))
    return output_path
