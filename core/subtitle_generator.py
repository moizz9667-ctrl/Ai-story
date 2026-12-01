"""Generate and style subtitles for clips."""
from pathlib import Path
from core.transcription import segments_to_srt
from utils.logging import get_logger

log = get_logger("subtitle_generator")

SUBTITLE_STYLES = {
    "classic": "FontSize=16,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,Outline=2,Shadow=1,Alignment=2",
    "bold_cinematic": "FontSize=20,Bold=1,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,Outline=3,Shadow=2,Alignment=2",
    "highlighted": "FontSize=18,PrimaryColour=&H00FFFF,OutlineColour=&H000000,Outline=2,Bold=1,Alignment=2",
    "modern": "FontSize=18,PrimaryColour=&HFFFFFF,BackColour=&H80000000,Outline=1,Shadow=0,Alignment=2,MarginV=20",
}


def generate_subtitles_for_clip(
    segments: list[dict],
    clip_start: float,
    clip_end: float,
    output_path: Path,
    style: str = "modern",
) -> Path:
    """Generate SRT for a clip, adjusting timestamps relative to clip start."""
    clip_segments = []
    for seg in segments:
        # Include segments that overlap with clip window
        if seg["end"] < clip_start or seg["start"] > clip_end:
            continue
        adjusted = {
            "start": max(0.0, seg["start"] - clip_start),
            "end": min(clip_end - clip_start, seg["end"] - clip_start),
            "text": seg["text"],
        }
        if adjusted["end"] > adjusted["start"]:
            clip_segments.append(adjusted)

    if not clip_segments:
        log.warning("No subtitle segments found for clip %.1f-%.1f", clip_start, clip_end)
        return None

    segments_to_srt(clip_segments, output_path)
    log.debug("Subtitles written: %s (%d segs)", output_path.name, len(clip_segments))
    return output_path


def get_ffmpeg_subtitle_filter(style: str = "modern") -> str:
    return SUBTITLE_STYLES.get(style, SUBTITLE_STYLES["modern"])
