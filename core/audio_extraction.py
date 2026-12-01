"""Extract audio from video for transcription."""
from pathlib import Path
from utils.ffmpeg_utils import extract_audio
from utils.config import TEMP_DIR
from utils.logging import get_logger

log = get_logger("audio_extraction")


def extract_audio_for_transcription(video_path: Path, project_id: int) -> Path:
    audio_dir = TEMP_DIR / f"project_{project_id}"
    audio_dir.mkdir(parents=True, exist_ok=True)
    audio_path = audio_dir / "audio.wav"
    log.info("Extracting audio for project %d", project_id)
    extract_audio(video_path, audio_path)
    log.info("Audio extracted: %s (%.1f MB)", audio_path, audio_path.stat().st_size / 1e6)
    return audio_path
