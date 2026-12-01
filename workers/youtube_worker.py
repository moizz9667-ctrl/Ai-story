"""Background worker for YouTube video download via yt-dlp."""
from __future__ import annotations
import re
from pathlib import Path
from PySide6.QtCore import QThread, Signal
from utils.logging import get_logger

log = get_logger("youtube_worker")

# Regex for valid YouTube URLs
_YT_RE = re.compile(
    r"(?:https?://)?(?:www\.|m\.)?(?:youtube\.com/watch\?.*v=|youtu\.be/)"
    r"([A-Za-z0-9_\-]{11})"
)


def is_valid_youtube_url(url: str) -> bool:
    return bool(_YT_RE.search(url.strip()))


class YouTubeMetadataWorker(QThread):
    """Fetch video metadata (title, channel, duration, thumbnail) without downloading."""
    finished = Signal(dict)   # metadata dict
    error    = Signal(str)

    def __init__(self, url: str):
        super().__init__()
        self.url = url.strip()

    def run(self):
        try:
            import yt_dlp
            opts = {
                "quiet": True,
                "no_warnings": True,
                "skip_download": True,
                "noplaylist": True,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self.url, download=False)

            # Pick best thumbnail
            thumbnails = info.get("thumbnails") or []
            thumb_url = ""
            for t in reversed(thumbnails):
                if t.get("url"):
                    thumb_url = t["url"]
                    break

            meta = {
                "title":        info.get("title", "Unknown"),
                "channel":      info.get("channel") or info.get("uploader", "Unknown"),
                "duration":     info.get("duration", 0),          # seconds
                "view_count":   info.get("view_count", 0),
                "thumbnail_url": thumb_url,
                "webpage_url":  info.get("webpage_url", self.url),
                "is_live":      info.get("is_live", False),
                "availability": info.get("availability", "public"),
                "filesize_approx": _estimate_size(info),
            }
            self.finished.emit(meta)
        except Exception as e:
            log.exception("Metadata fetch error")
            self.error.emit(_friendly_error(str(e)))


class YouTubeDownloadWorker(QThread):
    """Download a YouTube video to disk with live progress reporting."""
    progress  = Signal(int, str)   # percent, message
    finished  = Signal(str)        # local file path
    error     = Signal(str)

    def __init__(self, url: str, dest_dir: Path, preferred_height: int = 1080):
        super().__init__()
        self.url            = url.strip()
        self.dest_dir       = Path(dest_dir)
        self.preferred_height = preferred_height
        self._cancelled     = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            import yt_dlp

            self.dest_dir.mkdir(parents=True, exist_ok=True)
            out_template = str(self.dest_dir / "%(title).80s.%(ext)s")

            def progress_hook(d):
                if self._cancelled:
                    raise yt_dlp.utils.DownloadCancelled("User cancelled")

                status = d.get("status")
                if status == "downloading":
                    total  = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                    done   = d.get("downloaded_bytes", 0)
                    pct    = int(done / total * 90) if total else 0
                    speed  = d.get("speed") or 0
                    speed_str = f"{speed/1024/1024:.1f} MB/s" if speed else ""
                    eta    = d.get("eta")
                    eta_str = f"  ETA {eta}s" if eta else ""
                    self.progress.emit(pct, f"Downloading…  {speed_str}{eta_str}")
                elif status == "finished":
                    self.progress.emit(92, "Processing video…")

            fmt = (
                f"bestvideo[height<={self.preferred_height}][ext=mp4]"
                f"+bestaudio[ext=m4a]/"
                f"bestvideo[height<={self.preferred_height}]+bestaudio/"
                f"best[height<={self.preferred_height}]/best"
            )
            opts = {
                "format":          fmt,
                "outtmpl":         out_template,
                "quiet":           True,
                "no_warnings":     True,
                "noplaylist":      True,
                "merge_output_format": "mp4",
                "progress_hooks":  [progress_hook],
                "postprocessors": [{
                    "key": "FFmpegVideoConvertor",
                    "preferedformat": "mp4",
                }],
            }

            self.progress.emit(2, "Starting download…")
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self.url, download=True)
                local_path = ydl.prepare_filename(info)

            # Normalise extension
            local_path = Path(local_path)
            if not local_path.exists():
                # yt-dlp may have renamed to .mp4 after merge
                local_path = local_path.with_suffix(".mp4")

            if not local_path.exists():
                raise FileNotFoundError(f"Downloaded file not found: {local_path}")

            self.progress.emit(100, "Download complete")
            self.finished.emit(str(local_path))

        except Exception as e:
            if self._cancelled:
                log.info("Download cancelled by user")
                return
            log.exception("Download error")
            self.error.emit(_friendly_error(str(e)))


# ── Helpers ───────────────────────────────────────────────────────────────────

def _estimate_size(info: dict) -> int:
    """Return approximate file size in bytes, or 0 if unknown."""
    if info.get("filesize"):
        return info["filesize"]
    if info.get("filesize_approx"):
        return info["filesize_approx"]
    # Rough guess: bitrate × duration
    tbr = info.get("tbr") or 0
    dur = info.get("duration") or 0
    if tbr and dur:
        return int(tbr * 1000 / 8 * dur)
    return 0


def _friendly_error(msg: str) -> str:
    msg_l = msg.lower()
    if "video unavailable" in msg_l or "private video" in msg_l:
        return "This video is unavailable or private."
    if "age" in msg_l and "restrict" in msg_l:
        return "This video is age-restricted. Sign in via cookies to access it."
    if "copyright" in msg_l or "blocked" in msg_l:
        return "This video is blocked due to copyright restrictions."
    if "network" in msg_l or "connection" in msg_l or "unable to download" in msg_l:
        return "Network error — check your internet connection and try again."
    if "no video formats" in msg_l:
        return "No downloadable formats found for this video."
    if "unsupported url" in msg_l:
        return "Invalid or unsupported YouTube URL."
    return msg[:200]
