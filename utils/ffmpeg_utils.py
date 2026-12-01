"""FFmpeg utility functions."""
import subprocess
import shutil
import json
from pathlib import Path
from utils.logging import get_logger

log = get_logger("ffmpeg")


def check_ffmpeg() -> tuple[bool, str]:
    """Return (available, version_string)."""
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        return False, "FFmpeg or FFprobe not found in PATH"
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True, text=True, timeout=10
        )
        line = result.stdout.splitlines()[0] if result.stdout else "unknown"
        return True, line
    except Exception as e:
        return False, str(e)


def probe_video(path: Path) -> dict:
    """Return ffprobe JSON for the given file."""
    cmd = [
        "ffprobe", "-v", "quiet",
        "-print_format", "json",
        "-show_format", "-show_streams",
        str(path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe error: {result.stderr}")
    return json.loads(result.stdout)


def extract_audio(video_path: Path, audio_path: Path, progress_cb=None) -> None:
    """Extract audio as 16kHz mono WAV for Whisper."""
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        str(audio_path),
    ]
    log.info("Extracting audio: %s", audio_path)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        raise RuntimeError(f"Audio extraction failed: {result.stderr}")


def cut_clip(
    video_path: Path,
    output_path: Path,
    start: float,
    end: float,
    extra_args: list[str] | None = None,
) -> None:
    """Cut a clip from video_path[start:end] to output_path."""
    duration = end - start
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(start),
        "-i", str(video_path),
        "-t", str(duration),
        "-c:v", "libx264",
        "-c:a", "aac",
        "-movflags", "+faststart",
    ]
    if extra_args:
        cmd.extend(extra_args)
    cmd.append(str(output_path))
    log.debug("Cutting clip: %s", cmd)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        raise RuntimeError(f"Clip cut failed: {result.stderr}")


def convert_to_tiktok(
    input_path: Path,
    output_path: Path,
    layout: str = "blur_bg",
    subtitle_path: Path | None = None,
) -> None:
    """Convert clip to 1080x1920 TikTok format."""
    if layout == "center_crop":
        vf = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920"
        )
    elif layout == "blur_bg":
        # Blurred background + fitted original
        vf = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,boxblur=20:5[bg];"
            "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,"
            "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black@0[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2"
        )
    else:
        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"

    cmd = [
        "ffmpeg", "-y",
        "-i", str(input_path),
    ]

    if subtitle_path and subtitle_path.exists():
        # Burn subtitles
        vf_with_subs = f"{vf},subtitles='{subtitle_path}':force_style='FontSize=18,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,Outline=2'"
        cmd += ["-vf", vf_with_subs]
    else:
        cmd += ["-filter_complex" if ";" in vf else "-vf", vf]

    cmd += [
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-r", "30",
        "-movflags", "+faststart",
        str(output_path),
    ]
    log.debug("TikTok convert: %s", output_path.name)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        raise RuntimeError(f"TikTok conversion failed: {result.stderr}")


def generate_thumbnail(video_path: Path, thumb_path: Path, timestamp: float = 5.0) -> None:
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(timestamp),
        "-i", str(video_path),
        "-vframes", "1",
        "-q:v", "2",
        str(thumb_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise RuntimeError(f"Thumbnail failed: {result.stderr}")
