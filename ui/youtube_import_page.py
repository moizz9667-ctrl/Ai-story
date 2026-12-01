"""YouTube Import page — fetches metadata then downloads via yt-dlp."""
from __future__ import annotations
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QFrame, QProgressBar, QSizePolicy, QGridLayout,
    QScrollArea
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QPixmap, QColor
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply

from ui.components.widgets import SectionHeader, Divider, ProgressCard, make_label
from workers.youtube_worker import (
    YouTubeMetadataWorker, YouTubeDownloadWorker, is_valid_youtube_url
)
from utils.config import PROJECTS_DIR
from utils.logging import get_logger

log = get_logger("youtube_import")


def _fmt_duration(secs: int) -> str:
    if not secs:
        return "Unknown"
    h, rem = divmod(int(secs), 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _fmt_size(b: int) -> str:
    if not b:
        return "Unknown"
    if b >= 1_073_741_824:
        return f"{b/1_073_741_824:.1f} GB"
    return f"{b/1_048_576:.0f} MB"


class _ThumbnailWidget(QLabel):
    """Displays a remote thumbnail fetched over HTTP."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(320, 180)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(
            "background:#0D1120; border-radius:8px; color:#3A3A6A; font-size:28px;"
        )
        self.setText("▶")
        self._nam = QNetworkAccessManager(self)
        self._nam.finished.connect(self._on_reply)

    def load_url(self, url: str):
        if not url:
            return
        req = QNetworkRequest(url)  # type: ignore[arg-type]
        from PySide6.QtCore import QUrl
        req = QNetworkRequest(QUrl(url))
        self._nam.get(req)

    def _on_reply(self, reply: QNetworkReply):
        if reply.error() == QNetworkReply.NoError:
            data = reply.readAll()
            px = QPixmap()
            px.loadFromData(data)
            if not px.isNull():
                self.setPixmap(
                    px.scaled(320, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )
        reply.deleteLater()


class YouTubeImportPage(QWidget):
    """Full YouTube import workflow widget, embedded inside UploadPage tabs."""

    project_created = Signal(int)   # project_id — mirrors UploadPage signal

    def __init__(self, db_session):
        super().__init__()
        self.db_session  = db_session
        self._meta       = None
        self._worker     = None
        self._dl_worker  = None
        self._build_ui()

    # ── UI construction ────────────────────────────────────────────────────

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        # ── URL input row ─────────────────────────────────────────────────
        url_card = QFrame()
        url_card.setObjectName("card")
        url_layout = QVBoxLayout(url_card)
        url_layout.setContentsMargins(20, 16, 20, 16)
        url_layout.setSpacing(12)

        url_hdr = QLabel("YouTube URL")
        url_hdr.setStyleSheet("font-weight:700; font-size:14px; color:#E8E8F4;")
        url_layout.addWidget(url_hdr)

        row = QHBoxLayout()
        self._url_edit = QLineEdit()
        self._url_edit.setPlaceholderText(
            "Paste YouTube URL — e.g. https://www.youtube.com/watch?v=… or youtu.be/…"
        )
        self._url_edit.setMinimumHeight(40)
        self._url_edit.textChanged.connect(self._on_url_changed)
        self._url_edit.returnPressed.connect(self._fetch_metadata)

        self._fetch_btn = QPushButton("Fetch Info")
        self._fetch_btn.setObjectName("secondaryButton")
        self._fetch_btn.setFixedWidth(110)
        self._fetch_btn.setEnabled(False)
        self._fetch_btn.clicked.connect(self._fetch_metadata)

        row.addWidget(self._url_edit, 1)
        row.addWidget(self._fetch_btn)
        url_layout.addLayout(row)

        self._url_error = QLabel()
        self._url_error.setStyleSheet("color:#E74C3C; font-size:12px;")
        self._url_error.hide()
        url_layout.addWidget(self._url_error)

        layout.addWidget(url_card)

        # ── Metadata preview card ─────────────────────────────────────────
        self._meta_card = QFrame()
        self._meta_card.setObjectName("card")
        self._meta_card.hide()
        meta_layout = QHBoxLayout(self._meta_card)
        meta_layout.setContentsMargins(20, 16, 20, 16)
        meta_layout.setSpacing(20)

        self._thumb = _ThumbnailWidget()
        meta_layout.addWidget(self._thumb)

        grid = QGridLayout()
        grid.setSpacing(8)
        self._meta_labels: dict[str, QLabel] = {}
        for i, (key, display) in enumerate([
            ("title",    "Title"),
            ("channel",  "Channel"),
            ("duration", "Duration"),
            ("size",     "Est. Size"),
            ("avail",    "Availability"),
        ]):
            lbl = QLabel(f"{display}:")
            lbl.setStyleSheet("color:#6060A0; font-size:12px; font-weight:600;")
            val = QLabel("—")
            val.setStyleSheet("color:#C8C8E8; font-size:12px;")
            val.setWordWrap(True)
            grid.addWidget(lbl, i, 0, Qt.AlignTop)
            grid.addWidget(val, i, 1, Qt.AlignTop)
            self._meta_labels[key] = val

        grid.setColumnStretch(1, 1)
        meta_layout.addLayout(grid, 1)
        layout.addWidget(self._meta_card)

        # ── Project name ──────────────────────────────────────────────────
        self._name_card = QFrame()
        self._name_card.setObjectName("card")
        self._name_card.hide()
        name_layout = QHBoxLayout(self._name_card)
        name_layout.setContentsMargins(20, 14, 20, 14)
        lbl = QLabel("Project Name:")
        lbl.setStyleSheet("font-weight:700; color:#C8C8E8;")
        lbl.setFixedWidth(120)
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("Auto-filled from video title…")
        self._name_edit.setMinimumHeight(36)
        name_layout.addWidget(lbl)
        name_layout.addWidget(self._name_edit, 1)
        layout.addWidget(self._name_card)

        # ── Download progress ─────────────────────────────────────────────
        self._progress_card = ProgressCard("Downloading from YouTube")
        self._progress_card.hide()
        layout.addWidget(self._progress_card)

        layout.addStretch()

        # ── Action buttons ────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        self._download_btn = QPushButton("Import Video & Create Project")
        self._download_btn.setObjectName("primaryButton")
        self._download_btn.setEnabled(False)
        self._download_btn.clicked.connect(self._start_download)

        self._cancel_btn = QPushButton("Cancel Download")
        self._cancel_btn.setObjectName("secondaryButton")
        self._cancel_btn.hide()
        self._cancel_btn.clicked.connect(self._cancel_download)

        btn_row.addStretch()
        btn_row.addWidget(self._cancel_btn)
        btn_row.addWidget(self._download_btn)
        layout.addLayout(btn_row)

        scroll.setWidget(inner)
        outer.addWidget(scroll)

    # ── URL handling ───────────────────────────────────────────────────────

    def _on_url_changed(self, text: str):
        self._url_error.hide()
        self._fetch_btn.setEnabled(bool(text.strip()))
        # Hide old preview on new URL
        if self._meta_card.isVisible():
            self._meta_card.hide()
            self._name_card.hide()
            self._download_btn.setEnabled(False)

    def _fetch_metadata(self):
        url = self._url_edit.text().strip()
        if not url:
            return
        if not is_valid_youtube_url(url):
            self._show_url_error("Invalid YouTube URL — paste a youtube.com or youtu.be link.")
            return

        self._fetch_btn.setEnabled(False)
        self._fetch_btn.setText("Fetching…")
        self._url_error.hide()

        self._worker = YouTubeMetadataWorker(url)
        self._worker.finished.connect(self._on_metadata)
        self._worker.error.connect(self._on_metadata_error)
        self._worker.start()

    def _on_metadata(self, meta: dict):
        self._meta = meta
        self._fetch_btn.setEnabled(True)
        self._fetch_btn.setText("Fetch Info")

        if meta.get("is_live"):
            self._show_url_error("Live streams are not supported.")
            return

        # Populate preview
        self._thumb.load_url(meta.get("thumbnail_url", ""))
        self._meta_labels["title"].setText(meta.get("title", "Unknown"))
        self._meta_labels["channel"].setText(meta.get("channel", "Unknown"))
        self._meta_labels["duration"].setText(_fmt_duration(meta.get("duration", 0)))
        self._meta_labels["size"].setText(_fmt_size(meta.get("filesize_approx", 0)))
        avail = meta.get("availability", "public").replace("_", " ").capitalize()
        self._meta_labels["avail"].setText(avail)

        # Pre-fill project name
        title = meta.get("title", "")
        safe  = "".join(c for c in title if c.isalnum() or c in " _-")[:80].strip()
        self._name_edit.setText(safe or "YouTube Import")

        self._meta_card.show()
        self._name_card.show()
        self._download_btn.setEnabled(True)

    def _on_metadata_error(self, msg: str):
        self._fetch_btn.setEnabled(True)
        self._fetch_btn.setText("Fetch Info")
        self._show_url_error(f"Could not fetch video info: {msg}")

    def _show_url_error(self, msg: str):
        self._url_error.setText(f"⚠  {msg}")
        self._url_error.show()

    # ── Download ───────────────────────────────────────────────────────────

    def _start_download(self):
        if not self._meta:
            return

        url   = self._url_edit.text().strip()
        name  = self._name_edit.text().strip() or "YouTube Import"
        # Sanitise name for directory
        safe_name = "".join(c for c in name if c.isalnum() or c in " _-")[:60].strip()
        dest  = PROJECTS_DIR / safe_name.replace(" ", "_")

        self._download_btn.setEnabled(False)
        self._cancel_btn.show()
        self._progress_card.show()
        self._progress_card.reset()

        self._dl_worker = YouTubeDownloadWorker(url, dest)
        self._dl_worker.progress.connect(self._on_dl_progress)
        self._dl_worker.finished.connect(lambda path: self._on_dl_finished(path, name))
        self._dl_worker.error.connect(self._on_dl_error)
        self._dl_worker.start()

    def _on_dl_progress(self, pct: int, msg: str):
        self._progress_card.update(pct, msg)

    def _on_dl_finished(self, local_path: str, project_name: str):
        self._cancel_btn.hide()
        self._progress_card.update(100, "Creating project…")

        video_path = Path(local_path)
        from database.database import get_session
        from database.repository import ProjectRepository
        from core.video_metadata import extract_metadata

        session = get_session()
        try:
            meta_info = extract_metadata(video_path)
            repo = ProjectRepository(session)
            project = repo.create(
                name=project_name,
                video_path=str(video_path),
            )
            repo.update_metadata(
                project.id,
                duration=meta_info.duration,
                resolution=meta_info.resolution,
                file_size=meta_info.file_size,
            )
            pid = project.id
        except Exception as e:
            log.exception("Project creation failed")
            self._on_dl_error(f"Could not create project: {e}")
            return
        finally:
            session.close()

        self._reset_ui()
        log.info("YouTube import complete — project %d", pid)
        self.project_created.emit(pid)

    def _on_dl_error(self, msg: str):
        self._cancel_btn.hide()
        self._download_btn.setEnabled(True)
        self._progress_card.hide()
        self._show_url_error(f"Download failed: {msg}")

    def _cancel_download(self):
        if self._dl_worker:
            self._dl_worker.cancel()
        self._cancel_btn.hide()
        self._download_btn.setEnabled(True)
        self._progress_card.update(0, "Cancelled")
        QTimer.singleShot(1500, self._progress_card.hide)

    def _reset_ui(self):
        self._meta = None
        self._url_edit.clear()
        self._name_edit.clear()
        self._meta_card.hide()
        self._name_card.hide()
        self._progress_card.hide()
        self._download_btn.setEnabled(False)
        self._fetch_btn.setEnabled(False)
        self._fetch_btn.setText("Fetch Info")
