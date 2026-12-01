"""Transcription using faster-whisper."""
from pathlib import Path
from dataclasses import dataclass
from typing import Callable
from utils.config import WHISPER_MODEL, WHISPER_LANGUAGE
from utils.logging import get_logger

log = get_logger("transcription")


@dataclass
class TranscriptSegment:
    start: float
    end: float
    text: str


@dataclass
class TranscriptionResult:
    full_text: str
    segments: list[TranscriptSegment]
    language: str

    def to_serializable(self) -> dict:
        return {
            "full_text": self.full_text,
            "segments": [
                {"start": s.start, "end": s.end, "text": s.text}
                for s in self.segments
            ],
            "language": self.language,
        }

    @staticmethod
    def segments_to_list(segments: list[TranscriptSegment]) -> list[dict]:
        return [{"start": s.start, "end": s.end, "text": s.text} for s in segments]


def transcribe_audio(
    audio_path: Path,
    model_size: str = None,
    progress_cb: Callable[[int, str], None] = None,
) -> TranscriptionResult:
    """Transcribe audio file using faster-whisper."""
    from faster_whisper import WhisperModel

    model_size = model_size or WHISPER_MODEL
    log.info("Loading Whisper model: %s", model_size)
    if progress_cb:
        progress_cb(5, f"Loading Whisper model ({model_size})…")

    model = WhisperModel(model_size, device="cpu", compute_type="int8")

    log.info("Transcribing: %s", audio_path)
    if progress_cb:
        progress_cb(15, "Transcribing audio…")

    segments_iter, info = model.transcribe(
        str(audio_path),
        language=WHISPER_LANGUAGE,
        beam_size=5,
        word_timestamps=True,
        vad_filter=True,
    )

    segments = []
    full_parts = []
    for seg in segments_iter:
        t = seg.text.strip()
        if t:
            segments.append(TranscriptSegment(start=seg.start, end=seg.end, text=t))
            full_parts.append(t)

    full_text = " ".join(full_parts)
    log.info("Transcription done. %d segments, %d chars", len(segments), len(full_text))
    if progress_cb:
        progress_cb(100, "Transcription complete")

    return TranscriptionResult(
        full_text=full_text,
        segments=segments,
        language=info.language or WHISPER_LANGUAGE,
    )


def segments_to_srt(segments: list[dict], output_path: Path) -> Path:
    """Write segments to SRT subtitle file."""
    lines = []
    for i, seg in enumerate(segments, 1):
        start = _fmt_srt_time(seg["start"])
        end = _fmt_srt_time(seg["end"])
        lines.append(f"{i}\n{start} --> {end}\n{seg['text'].strip()}\n")
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def _fmt_srt_time(seconds: float) -> str:
    ms = int((seconds % 1) * 1000)
    s = int(seconds) % 60
    m = int(seconds // 60) % 60
    h = int(seconds // 3600)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
