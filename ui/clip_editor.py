"""Clip editor dialog — adjust timestamps, title, subtitle style, preview."""
from pathlib import Path
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QDoubleSpinBox, QComboBox, QFrame, QSplitter,
    QTextEdit, QGroupBox, QWidget, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from ui.video_player import VideoPlayer, _fmt
from ui.components.widgets import make_label, ScoreBadge, Divider
from utils.logging import get_logger

log = get_logger("clip_editor")

SUBTITLE_STYLES = ["modern", "bold_cinematic", "classic", "highlighted"]
LAYOUT_OPTIONS = {
    "Blur Background": "blur_bg",
    "Smart Center Crop": "center_crop",
    "Full Screen Crop": "fullscreen",
}


class ClipEditorDialog(QDialog):
    clip_updated = Signal(dict)   # emits updated clip data

    def __init__(self, clip, source_video_path: str, all_segments: list, parent=None):
        super().__init__(parent)
        self.clip = clip
        self.source_video = Path(source_video_path)
        self.all_segments = all_segments
        self._player = None

        self.setWindowTitle(f"Edit Clip — {clip.title or 'Untitled'}")
        self.setMinimumSize(900, 650)
        self._build_ui()
        self._load_data()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Header
        header = QFrame()
        header.setStyleSheet("background: #16213E; padding: 12px 20px;")
        header.setFixedHeight(60)
        hl = QHBoxLayout(header)
        title_lbl = QLabel(f"✂️  Clip Editor")
        title_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #E8E8F0;")
        self._score_badge = QLabel("Score: —")
        self._score_badge.setStyleSheet(
            "background: #7B2FBE; color: white; border-radius: 8px; padding: 4px 12px; font-size: 12px;"
        )
        hl.addWidget(title_lbl)
        hl.addStretch()
        hl.addWidget(self._score_badge)
        layout.addWidget(header)

        # Main splitter
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(2)
        splitter.setStyleSheet("QSplitter::handle { background: #1E3A5F; }")

        # Left: player + timeline
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(16, 16, 8, 16)
        left_layout.setSpacing(12)

        left_layout.addWidget(make_label("Preview", bold=True))

        self._player = VideoPlayer()
        self._player.setMinimumWidth(400)
        self._player.position_changed.connect(self._on_player_position)
        left_layout.addWidget(self._player, 1)

        # Timeline region editor
        tl_group = QGroupBox("Clip Region")
        self._style_group(tl_group)
        tl_layout = QVBoxLayout(tl_group)

        ts_row = QHBoxLayout()
        ts_row.addWidget(make_label("Start (s):", bold=True))
        self._start_spin = QDoubleSpinBox()
        self._start_spin.setRange(0, 9999)
        self._start_spin.setDecimals(2)
        self._start_spin.setSingleStep(0.5)
        self._start_spin.valueChanged.connect(self._on_region_changed)
        ts_row.addWidget(self._start_spin)

        ts_row.addWidget(make_label("End (s):", bold=True))
        self._end_spin = QDoubleSpinBox()
        self._end_spin.setRange(0, 9999)
        self._end_spin.setDecimals(2)
        self._end_spin.setSingleStep(0.5)
        self._end_spin.valueChanged.connect(self._on_region_changed)
        ts_row.addWidget(self._end_spin)
        tl_layout.addLayout(ts_row)

        self._duration_label = make_label("Duration: 0.0s")
        self._duration_label.setStyleSheet("color: #7B2FBE; font-size: 12px;")
        tl_layout.addWidget(self._duration_label)

        # Quick adjustment buttons
        adj_row = QHBoxLayout()
        for label, start_delta, end_delta in [
            ("-1s start", -1, 0), ("+1s start", 1, 0),
            ("-1s end", 0, -1), ("+1s end", 0, 1),
        ]:
            btn = QPushButton(label)
            btn.setObjectName("secondaryButton")
            btn.setFixedHeight(28)
            sd, ed = start_delta, end_delta
            btn.clicked.connect(lambda _, s=sd, e=ed: self._adjust_region(s, e))
            adj_row.addWidget(btn)
        tl_layout.addLayout(adj_row)

        btn_preview_region = QPushButton("▶ Preview This Clip")
        btn_preview_region.setObjectName("primaryButton")
        btn_preview_region.clicked.connect(self._preview_region)
        tl_layout.addWidget(btn_preview_region)

        left_layout.addWidget(tl_group)
        splitter.addWidget(left)

        # Right: metadata + render settings
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 16, 16, 16)
        right_layout.setSpacing(12)

        right_layout.addWidget(make_label("Clip Details", bold=True))

        # Title
        row_title = QHBoxLayout()
        row_title.addWidget(make_label("Title:", bold=True))
        self._title_edit = QLineEdit()
        self._title_edit.setPlaceholderText("Clip title…")
        row_title.addWidget(self._title_edit)
        right_layout.addLayout(row_title)

        # Selection reason
        right_layout.addWidget(make_label("Why this clip:", bold=True))
        self._reason_edit = QTextEdit()
        self._reason_edit.setMaximumHeight(70)
        self._reason_edit.setReadOnly(True)
        self._reason_edit.setStyleSheet("background: #0D1B2A; color: #8080A0; font-size: 12px; border-radius: 6px;")
        right_layout.addWidget(self._reason_edit)

        # Transcript excerpt
        right_layout.addWidget(make_label("Transcript excerpt:", bold=True))
        self._transcript_edit = QTextEdit()
        self._transcript_edit.setMaximumHeight(100)
        self._transcript_edit.setReadOnly(True)
        self._transcript_edit.setStyleSheet("background: #0D1B2A; color: #A0C0A0; font-size: 12px; "
                                             "border-radius: 6px; font-style: italic;")
        right_layout.addWidget(self._transcript_edit)

        # Render settings
        render_group = QGroupBox("Render Settings")
        self._style_group(render_group)
        rg_layout = QVBoxLayout(render_group)

        row_layout = QHBoxLayout()
        row_layout.addWidget(make_label("Layout:", bold=True))
        self._layout_combo = QComboBox()
        self._layout_combo.addItems(list(LAYOUT_OPTIONS.keys()))
        row_layout.addWidget(self._layout_combo)
        row_layout.addStretch()
        rg_layout.addLayout(row_layout)

        row_sub = QHBoxLayout()
        row_sub.addWidget(make_label("Subtitles:", bold=True))
        self._sub_combo = QComboBox()
        self._sub_combo.addItems(["Modern TikTok", "Bold Cinematic", "Classic White", "Highlighted"])
        row_sub.addWidget(self._sub_combo)
        row_sub.addStretch()
        rg_layout.addLayout(row_sub)

        right_layout.addWidget(render_group)

        # Scores (read-only)
        scores_group = QGroupBox("AI Scores")
        self._style_group(scores_group)
        sg = QVBoxLayout(scores_group)
        self._scores_label = QLabel()
        self._scores_label.setStyleSheet("color: #A0A0C0; font-size: 12px;")
        self._scores_label.setWordWrap(True)
        sg.addWidget(self._scores_label)
        right_layout.addWidget(scores_group)

        right_layout.addStretch()
        splitter.addWidget(right)
        splitter.setSizes([500, 380])

        layout.addWidget(splitter, 1)

        # Footer buttons
        footer = QFrame()
        footer.setStyleSheet("background: #16213E; padding: 12px 20px;")
        fl = QHBoxLayout(footer)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("secondaryButton")
        btn_cancel.clicked.connect(self.reject)

        btn_rerender = QPushButton("Save & Re-render")
        btn_rerender.setObjectName("primaryButton")
        btn_rerender.clicked.connect(self._save_and_rerender)

        btn_save = QPushButton("Save Changes")
        btn_save.setObjectName("primaryButton")
        btn_save.clicked.connect(self._save_changes)

        fl.addWidget(btn_cancel)
        fl.addStretch()
        fl.addWidget(btn_rerender)
        fl.addWidget(btn_save)
        layout.addWidget(footer)

    def _style_group(self, group: QGroupBox):
        group.setStyleSheet("""
            QGroupBox { color: #E8E8F0; font-weight: bold; border: 1px solid #1E3A5F;
                        border-radius: 8px; margin-top: 8px; padding-top: 12px; }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 4px; }
        """)

    def _load_data(self):
        self._title_edit.setText(self.clip.title or "")
        self._reason_edit.setPlainText(self.clip.selection_reason or "")
        self._transcript_edit.setPlainText(self.clip.transcript_excerpt or "")

        self._start_spin.blockSignals(True)
        self._end_spin.blockSignals(True)
        self._start_spin.setValue(self.clip.start_time)
        self._end_spin.setValue(self.clip.end_time)
        self._start_spin.blockSignals(False)
        self._end_spin.blockSignals(False)
        self._update_duration()

        score = self.clip.overall_score
        self._score_badge.setText(f"Score: {score:.0f}")

        self._scores_label.setText(
            f"Suspense: {self.clip.suspense_score:.0f}   "
            f"Emotional: {self.clip.emotional_score:.0f}   "
            f"Shock: {self.clip.shock_score:.0f}\n"
            f"Curiosity: {self.clip.curiosity_score:.0f}   "
            f"Context: {self.clip.context_score:.0f}   "
            f"TikTok: {self.clip.tiktok_score:.0f}"
        )

        # Layout/subtitle
        layout_map = {"blur_bg": "Blur Background", "center_crop": "Smart Center Crop", "fullscreen": "Full Screen Crop"}
        sub_map = {"modern": "Modern TikTok", "bold_cinematic": "Bold Cinematic", "classic": "Classic White", "highlighted": "Highlighted"}
        layout_text = layout_map.get(self.clip.layout or "blur_bg", "Blur Background")
        sub_text = sub_map.get(self.clip.subtitle_style or "modern", "Modern TikTok")
        idx = self._layout_combo.findText(layout_text)
        if idx >= 0:
            self._layout_combo.setCurrentIndex(idx)
        idx2 = self._sub_combo.findText(sub_text)
        if idx2 >= 0:
            self._sub_combo.setCurrentIndex(idx2)

        # Load video into player
        if self.source_video.exists():
            self._player.load(self.source_video)
            self._player.set_region(self.clip.start_time, self.clip.end_time)

    def _update_duration(self):
        d = self._end_spin.value() - self._start_spin.value()
        self._duration_label.setText(f"Duration: {d:.1f}s  ({_fmt(self._start_spin.value())} → {_fmt(self._end_spin.value())})")
        if d < 5:
            self._duration_label.setStyleSheet("color: #E74C3C; font-size: 12px;")
        elif d > 90:
            self._duration_label.setStyleSheet("color: #E67E22; font-size: 12px;")
        else:
            self._duration_label.setStyleSheet("color: #7B2FBE; font-size: 12px;")

    def _on_region_changed(self):
        self._update_duration()
        self._player.set_region(self._start_spin.value(), self._end_spin.value())

    def _adjust_region(self, start_delta: float, end_delta: float):
        if start_delta:
            new_start = max(0, self._start_spin.value() + start_delta)
            self._start_spin.setValue(new_start)
        if end_delta:
            new_end = max(self._start_spin.value() + 5, self._end_spin.value() + end_delta)
            self._end_spin.setValue(new_end)

    def _preview_region(self):
        self._player.set_region(self._start_spin.value(), self._end_spin.value())
        self._player._loop_btn.setChecked(True)
        self._player._toggle_play()

    def _on_player_position(self, pos: float):
        pass  # Could highlight transcript

    def _collect_data(self) -> dict:
        sub_map = {"Modern TikTok": "modern", "Bold Cinematic": "bold_cinematic",
                   "Classic White": "classic", "Highlighted": "highlighted"}
        return {
            "title": self._title_edit.text().strip() or self.clip.title,
            "start_time": self._start_spin.value(),
            "end_time": self._end_spin.value(),
            "layout": LAYOUT_OPTIONS.get(self._layout_combo.currentText(), "blur_bg"),
            "subtitle_style": sub_map.get(self._sub_combo.currentText(), "modern"),
            "clip_id": self.clip.id,
            "rerender": False,
        }

    def _save_changes(self):
        data = self._collect_data()
        self._persist(data)
        self.clip_updated.emit(data)
        self.accept()

    def _save_and_rerender(self):
        data = self._collect_data()
        data["rerender"] = True
        self._persist(data)
        self.clip_updated.emit(data)
        self.accept()

    def _persist(self, data: dict):
        from database.database import get_session
        from database.repository import ClipRepository
        session = get_session()
        try:
            ClipRepository(session).update(
                data["clip_id"],
                title=data["title"],
                start_time=data["start_time"],
                end_time=data["end_time"],
                layout=data["layout"],
                subtitle_style=data["subtitle_style"],
                render_status="pending" if data.get("rerender") else None,
            )
        finally:
            session.close()

    def closeEvent(self, event):
        if self._player:
            self._player.cleanup()
        super().closeEvent(event)
