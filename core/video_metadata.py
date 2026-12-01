"""Extract metadata from video files using ffprobe."""
from dataclasses import dataclass
from pathlib import Path
from utils.ffmpeg_utils import probe_video, generate_thumbnail
from utils.logging import get_logger

log = get_logger("video_metadata")


@dataclass
class VideoInfo:
    path: Path
    duration: float
    width: int
    height: int
    fps: float
    file_size: int
    video_codec: str
    audio_codec: str
    has_audio: bool

    @property
    def resolution(self) -> str:
        return f"{self.width}x{self.height}"

    @property
    def duration_str(self) -> str:
        h = int(self.duration // 3600)
        m = int((self.duration % 3600) // 60)
        s = int(self.duration % 60)
        return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"

    @property
    def file_size_mb(self) -> float:
        return self.file_size / (1024 * 1024)


def extract_metadata(video_path: Path) -> VideoInfo:
    info = probe_video(video_path)

    fmt = info.get("format", {})
    duration = float(fmt.get("duration", 0))
    file_size = int(fmt.get("size", video_path.stat().st_size))

    video_stream = None
    audio_stream = None
    for s in info.get("streams", []):
        if s.get("codec_type") == "video" and not video_stream:
            video_stream = s
        elif s.get("codec_type") == "audio" and not audio_stream:
            audio_stream = s

    if not video_stream:
        raise ValueError("No video stream found")

    width = int(video_stream.get("width", 0))
    height = int(video_stream.get("height", 0))
    fps_str = video_stream.get("r_frame_rate", "30/1")
    try:
        num, den = fps_str.split("/")
        fps = float(num) / float(den)
    except Exception:
        fps = 30.0

    video_codec = video_stream.get("codec_name", "unknown")
    audio_codec = audio_stream.get("codec_name", "unknown") if audio_stream else "none"

    return VideoInfo(
        path=video_path,
        duration=duration,
        width=width,
        height=height,
        fps=fps,
        file_size=file_size,
        video_codec=video_codec,
        audio_codec=audio_codec,
        has_audio=audio_stream is not None,
    )


def get_thumbnail(video_path: Path, thumb_path: Path, timestamp: float = None) -> Path:
    if timestamp is None:
        try:
            info = extract_metadata(video_path)
            timestamp = min(5.0, info.duration * 0.1)
        except Exception:
            timestamp = 2.0
    generate_thumbnail(video_path, thumb_path, timestamp)
    return thumb_path
