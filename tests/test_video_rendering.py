"""Tests for video metadata and rendering utilities."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import subprocess
import tempfile
from pathlib import Path
from utils.validation import validate_video_file, validate_timestamps, sanitize_filename
from utils.ffmpeg_utils import check_ffmpeg


def _create_test_video(path: Path, duration: float = 5.0):
    """Create a minimal test video using ffmpeg."""
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=c=blue:size=320x240:duration={duration}:rate=30",
        "-f", "lavfi", "-i", f"sine=frequency=440:duration={duration}",
        "-c:v", "libx264", "-c:a", "aac",
        "-shortest", str(path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, f"Failed to create test video: {result.stderr}"


def test_ffmpeg_available():
    ok, msg = check_ffmpeg()
    assert ok, f"FFmpeg not available: {msg}"
    print(f"✓ FFmpeg available: {msg[:50]}")


def test_validate_video_file_missing():
    ok, msg = validate_video_file(Path("/nonexistent/file.mp4"))
    assert not ok
    assert "not found" in msg.lower()
    print("✓ Missing file validation")


def test_validate_video_file_bad_extension():
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
        p = Path(f.name)
        f.write(b"not a video")
    try:
        ok, msg = validate_video_file(p)
        assert not ok
        assert "unsupported" in msg.lower()
        print("✓ Bad extension validation")
    finally:
        p.unlink()


def test_validate_timestamps():
    ok, _ = validate_timestamps(10.0, 40.0, 60.0)
    assert ok

    ok, msg = validate_timestamps(-1.0, 10.0, 60.0)
    assert not ok

    ok, msg = validate_timestamps(50.0, 40.0, 60.0)
    assert not ok

    ok, msg = validate_timestamps(0.0, 70.0, 60.0)
    assert not ok
    print("✓ Timestamp validation")


def test_sanitize_filename():
    assert sanitize_filename("Hello World! #1") == "Hello World_ _1"
    assert sanitize_filename("   leading spaces   ") == "leading spaces"
    long = "A" * 200
    assert len(sanitize_filename(long)) <= 80
    print("✓ Filename sanitization")


def test_video_metadata():
    with tempfile.TemporaryDirectory() as td:
        video_path = Path(td) / "test.mp4"
        _create_test_video(video_path, duration=5.0)
        assert video_path.exists()

        from core.video_metadata import extract_metadata
        info = extract_metadata(video_path)
        assert info.duration > 4.0
        assert info.width == 320
        assert info.height == 240
        assert info.has_audio
        assert info.fps > 0
        print(f"✓ Video metadata: {info.resolution}, {info.duration:.1f}s, {info.fps:.0f}fps")


def test_audio_extraction():
    with tempfile.TemporaryDirectory() as td:
        video_path = Path(td) / "test.mp4"
        audio_path = Path(td) / "audio.wav"
        _create_test_video(video_path, duration=3.0)

        from utils.ffmpeg_utils import extract_audio
        extract_audio(video_path, audio_path)
        assert audio_path.exists()
        assert audio_path.stat().st_size > 1000
        print(f"✓ Audio extraction: {audio_path.stat().st_size / 1024:.1f} KB")


def test_clip_cutting():
    with tempfile.TemporaryDirectory() as td:
        video_path = Path(td) / "source.mp4"
        clip_path = Path(td) / "clip.mp4"
        _create_test_video(video_path, duration=10.0)

        from utils.ffmpeg_utils import cut_clip
        cut_clip(video_path, clip_path, start=1.0, end=4.0)
        assert clip_path.exists()
        assert clip_path.stat().st_size > 1000

        from core.video_metadata import extract_metadata
        info = extract_metadata(clip_path)
        assert 2.5 <= info.duration <= 3.5  # ~3 seconds
        print(f"✓ Clip cutting: {info.duration:.1f}s")


def test_tiktok_conversion():
    with tempfile.TemporaryDirectory() as td:
        video_path = Path(td) / "source.mp4"
        tiktok_path = Path(td) / "tiktok.mp4"
        _create_test_video(video_path, duration=5.0)

        from utils.ffmpeg_utils import convert_to_tiktok
        convert_to_tiktok(video_path, tiktok_path, layout="blur_bg")
        assert tiktok_path.exists()

        from core.video_metadata import extract_metadata
        info = extract_metadata(tiktok_path)
        assert info.width == 1080
        assert info.height == 1920
        print(f"✓ TikTok conversion: {info.resolution}, {info.duration:.1f}s")


if __name__ == "__main__":
    test_ffmpeg_available()
    test_validate_video_file_missing()
    test_validate_video_file_bad_extension()
    test_validate_timestamps()
    test_sanitize_filename()
    test_video_metadata()
    test_audio_extraction()
    test_clip_cutting()
    test_tiktok_conversion()
    print("\nAll video rendering tests passed!")
