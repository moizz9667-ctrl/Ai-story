"""Video upload and project creation page — with YouTube Import tab."""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QFileDialog, QFrame, QSizePolicy, QGridLayout,
    QStackedWidget
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QPixmap, QDragEnterEvent, QDropEvent

from ui.components.widgets import SectionHeader, Divider, make_label
from core.video_metadata import extract_metadata, get_thumbnail
from utils.config import SUPPORTED_FORMATS, TEMP_DIR
from utils.validation import validate_video_file
from utils.logging import get_logger

log = get_logger("upload_page")


# ── Drop zone ─────────────────────────────────────────────────────────────────

class DropZone(QFrame):
    file_dropped = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(200)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(12)

        icon = QLabel("🎬")
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("font-size: 48px;")

        text = QLabel("Drop your video here\nor click Browse to select")
        text.setAlignment(Qt.AlignCenter)
        text.setStyleSheet("color: #8080A0; font-size: 14px;")

        formats = QLabel(f"Supported: {', '.join(SUPPORTED_FORMATS)}")
        formats.setAlignment(Qt.AlignCenter)
        formats.setStyleSheet("color: #606080; font-size: 12px;")

        layout.addWidget(icon)
        layout.addWidget(text)
        layout.addWidget(formats)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet(self.styleSheet() + "border-color: #9B40D8;")

    def dragLeaveEvent(self, event):
        self.setObjectName("dropZone")
        self.setStyle(self.style())

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            self.file_dropped.emit(urls[0].toLocalFile())


# ── Local-upload sub-page (unchanged logic) ───────────────────────────────────

class _LocalUploadWidget(QWidget):
    project_created = Signal(int)

    def __init__(self, db_session):
        super().__init__()
        self.db_session = db_session
        self._video_path = None
        self._video_info = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 20, 32, 24)
        layout.setSpacing(16)

        # Project name
        name_row = QHBoxLayout()
        name_row.addWidget(make_label("Project Name:", bold=True))
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("Enter project name…")
        name_row.addWidget(self._name_edit, 1)
        layout.addLayout(name_row)

        # Drop zone
        self._drop_zone = DropZone()
        self._drop_zone.file_dropped.connect(self._on_file_selected)
        layout.addWidget(self._drop_zone)

        # Browse button
        btn_row = QHBoxLayout()
        btn_browse = QPushButton("Browse Video…")
        btn_browse.setObjectName("secondaryButton")
        btn_browse.clicked.connect(self._browse_file)
        btn_row.addWidget(btn_browse)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # Video info card
        self._info_card = QFrame()
        self._info_card.setObjectName("card")
        self._info_card.hide()
        info_layout = QHBoxLayout(self._info_card)

        self._thumb_label = QLabel()
        self._thumb_label.setFixedSize(160, 90)
        self._thumb_label.setStyleSheet("background:#0D1B2A; border-radius:6px;")
        self._thumb_label.setAlignment(Qt.AlignCenter)
        info_layout.addWidget(self._thumb_label)

        meta_grid = QGridLayout()
        self._meta_labels = {}
        for i, key in enumerate(["Filename", "Duration", "Resolution", "Size", "FPS", "Codec"]):
            label = make_label(f"{key}:", bold=True)
            value = make_label("—")
            value.setStyleSheet("color: #A0A0C0;")
            meta_grid.addWidget(label, i, 0)
            meta_grid.addWidget(value, i, 1)
            self._meta_labels[key] = value

        info_layout.addLayout(meta_grid)
        info_layout.addStretch()
        layout.addWidget(self._info_card)

        # Error label
        self._error_label = QLabel()
        self._error_label.setStyleSheet("color: #E74C3C; font-size: 13px;")
        self._error_label.hide()
        layout.addWidget(self._error_label)

        # Output dir row
        out_row = QHBoxLayout()
        out_row.addWidget(make_label("Output Folder:", bold=True))
        self._out_edit = QLineEdit()
        self._out_edit.setPlaceholderText("Leave blank to use default")
        out_btn = QPushButton("Browse…")
        out_btn.setObjectName("secondaryButton")
        out_btn.clicked.connect(self._browse_output)
        out_row.addWidget(self._out_edit, 1)
        out_row.addWidget(out_btn)
        layout.addLayout(out_row)

        layout.addStretch()

        self._create_btn = QPushButton("Create Project & Start Analysis")
        self._create_btn.setObjectName("primaryButton")
        self._create_btn.setEnabled(False)
        self._create_btn.clicked.connect(self._create_project)
        layout.addWidget(self._create_btn)

    def _browse_file(self):
        exts = " ".join(f"*{e}" for e in SUPPORTED_FORMATS)
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Video File", "",
            f"Video Files ({exts});;All Files (*)"
        )
        if path:
            self._on_file_selected(path)

    def _browse_output(self):
        path = QFileDialog.getExistingDirectory(self, "Select Output Folder", "")
        if path:
            self._out_edit.setText(path)

    def _on_file_selected(self, path: str):
        self._error_label.hide()
        video_path = Path(path)
        ok, msg = validate_video_file(video_path)
        if not ok:
            self._show_error(msg)
            return

        try:
            info = extract_metadata(video_path)
            self._video_path = video_path
            self._video_info = info

            if not self._name_edit.text():
                self._name_edit.setText(video_path.stem)

            self._meta_labels["Filename"].setText(video_path.name)
            self._meta_labels["Duration"].setText(info.duration_str)
            self._meta_labels["Resolution"].setText(info.resolution)
            self._meta_labels["Size"].setText(f"{info.file_size_mb:.1f} MB")
            self._meta_labels["FPS"].setText(f"{info.fps:.1f}")
            self._meta_labels["Codec"].setText(info.video_codec)

            try:
                thumb_path = TEMP_DIR / f"thumb_{video_path.stem}.jpg"
                get_thumbnail(video_path, thumb_path)
                px = QPixmap(str(thumb_path)).scaled(
                    160, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self._thumb_label.setPixmap(px)
            except Exception:
                self._thumb_label.setText("🎬")

            self._info_card.show()
            self._create_btn.setEnabled(True)

        except Exception as e:
            self._show_error(f"Could not read video: {e}")

    def _show_error(self, msg: str):
        self._error_label.setText(f"⚠ {msg}")
        self._error_label.show()

    def _create_project(self):
        from database.database import get_session
        from database.repository import ProjectRepository

        name = self._name_edit.text().strip() or self._video_path.stem
        output_dir = self._out_edit.text().strip() or None

        session = get_session()
        try:
            repo = ProjectRepository(session)
            project = repo.create(
                name=name,
                video_path=str(self._video_path),
                output_dir=output_dir,
            )
            repo.update_metadata(
                project.id,
                duration=self._video_info.duration,
                resolution=self._video_info.resolution,
                file_size=self._video_info.file_size,
            )
            log.info("Created project %d: %s", project.id, name)
            self.project_created.emit(project.id)
        finally:
            session.close()

        # Reset
        self._video_path = None
        self._video_info = None
        self._name_edit.clear()
        self._out_edit.clear()
        self._info_card.hide()
        self._create_btn.setEnabled(False)


# ── Tab button ────────────────────────────────────────────────────────────────

class _TabBtn(QPushButton):
    def __init__(self, text: str):
        super().__init__(text)
        self.setCheckable(False)
        self.setFixedHeight(38)
        self.setMinimumWidth(180)
        self._active = False
        self._refresh()

    def set_active(self, active: bool):
        self._active = active
        self._refresh()

    def _refresh(self):
        if self._active:
            self.setStyleSheet(
                "QPushButton {"
                "  background: qlineargradient(x1:0,y1:0,x2:1,y2:0,"
                "    stop:0 #8B35D6, stop:1 #6020A0);"
                "  color: #FFFFFF; border-radius: 8px;"
                "  font-weight: 700; font-size: 13px; border: none; padding: 0 18px;"
                "}"
            )
        else:
            self.setStyleSheet(
                "QPushButton {"
                "  background: #1C1C32; color: #6060A0;"
                "  border-radius: 8px; font-size: 13px; border: none; padding: 0 18px;"
                "}"
                "QPushButton:hover { background: #242440; color: #A0A0D0; }"
            )


# ── Outer page (tabs + stack) ─────────────────────────────────────────────────

class UploadPage(QWidget):
    """New Project page — Upload from disk or Import from YouTube."""
    project_created = Signal(int)   # project_id

    def __init__(self, db_session):
        super().__init__()
        self.db_session = db_session
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 0)
        layout.setSpacing(0)

        # Header
        layout.addWidget(SectionHeader("New Project", "Upload a video or import from YouTube"))
        layout.addWidget(Divider())
        layout.addSpacing(16)

        # Tab bar
        tab_bar = QHBoxLayout()
        tab_bar.setSpacing(8)

        self._tab_upload = _TabBtn("  🎬  Upload Video")
        self._tab_yt     = _TabBtn("  ▶  Import from YouTube")
        self._tab_upload.clicked.connect(lambda: self._switch_tab(0))
        self._tab_yt.clicked.connect(lambda: self._switch_tab(1))

        tab_bar.addWidget(self._tab_upload)
        tab_bar.addWidget(self._tab_yt)
        tab_bar.addStretch()
        layout.addLayout(tab_bar)
        layout.addSpacing(12)

        # Stack
        self._stack = QStackedWidget()

        self._local_widget = _LocalUploadWidget(self.db_session)
        self._local_widget.project_created.connect(self.project_created)

        from ui.youtube_import_page import YouTubeImportPage
        self._yt_widget = YouTubeImportPage(self.db_session)
        self._yt_widget.project_created.connect(self.project_created)

        self._stack.addWidget(self._local_widget)
        self._stack.addWidget(self._yt_widget)

        layout.addWidget(self._stack, 1)

        self._switch_tab(0)

    def _switch_tab(self, idx: int):
        self._stack.setCurrentIndex(idx)
        self._tab_upload.set_active(idx == 0)
        self._tab_yt.set_active(idx == 1)
