"""Tests for transcription module."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import tempfile
import wave
import struct
import math
from pathlib import Path
from core.transcription import segments_to_srt, _fmt_srt_time, TranscriptSegment, TranscriptionResult


def _make_silent_wav(path: Path, duration_s: float = 2.0, sample_rate: int = 16000):
    """Create a silent WAV file for testing."""
    n_samples = int(duration_s * sample_rate)
    with wave.open(str(path), 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        # Write a simple 440Hz tone so it's not completely silent
        data = []
        for i in range(n_samples):
            val = int(1000 * math.sin(2 * math.pi * 440 * i / sample_rate))
            data.append(struct.pack('<h', val))
        wf.writeframes(b''.join(data))


def test_srt_formatting():
    assert _fmt_srt_time(0) == "00:00:00,000"
    assert _fmt_srt_time(61.5) == "00:01:01,500"
    assert _fmt_srt_time(3661.123) == "01:01:01,123"
    print("✓ SRT time formatting")


def test_segments_to_srt():
    segs = [
        {"start": 0.0, "end": 2.5, "text": "Hello world"},
        {"start": 3.0, "end": 5.5, "text": "This is a test"},
    ]
    with tempfile.NamedTemporaryFile(suffix=".srt", delete=False, mode='w') as f:
        out = Path(f.name)

    segments_to_srt(segs, out)
    content = out.read_text()
    assert "Hello world" in content
    assert "00:00:00,000 --> 00:00:02,500" in content
    assert "This is a test" in content
    out.unlink()
    print("✓ SRT generation")


def test_transcription_result():
    segs = [TranscriptSegment(0.0, 1.0, "Hello"), TranscriptSegment(1.5, 3.0, "World")]
    result = TranscriptionResult("Hello World", segs, "en")
    as_list = result.segments_to_list(result.segments)
    assert len(as_list) == 2
    assert as_list[0]["text"] == "Hello"
    print("✓ TranscriptionResult")


if __name__ == "__main__":
    test_srt_formatting()
    test_segments_to_srt()
    test_transcription_result()
    print("\nAll transcription tests passed!")
