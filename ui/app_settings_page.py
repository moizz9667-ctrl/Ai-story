"""App settings page — Whisper model, padding, output defaults, theme."""
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QComboBox, QSpinBox, QDoubleSpinBox,
    QLineEdit, QFileDialog, QCheckBox, QMessageBox
)
from PySide6.QtCore import Qt

from ui.components.widgets import SectionHeader, Divider, make_label
from utils.logging import get_logger

log = get_logger("app_settings")

WHISPER_MODELS = ["tiny", "base", "small", "medium", "large-v2", "large-v3"]
WHISPER_DESCRIPTIONS = {
    "tiny":     "Fastest, lowest accuracy (~1GB RAM)",
    "base":     "Good balance for most machines (~1GB RAM)",
    "small":    "Better accuracy, moderate speed (~2GB RAM)",
    "medium":   "High accuracy, slower (~5GB RAM)",
    "large-v2": "Best accuracy, requires GPU or lots of RAM (~10GB)",
    "large-v3": "Best accuracy v3, requires GPU or lots of RAM (~10GB)",
}


class AppSettingsPage(QWidget):
    def __init__(self):
        super().__init__()
        self._build_ui()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(32, 24, 32, 24)
        outer.setSpacing(16)

        outer.addWidget(SectionHeader("App Settings", "Whisper model, output directories and processing defaults"))
        outer.addWidget(Divider())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setSpacing(20)
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)

        # === Transcription ===
        layout.addWidget(self._section_header("Transcription"))
        trans_card = QFrame()
        trans_card.setObjectName("card")
        trans_layout = QVBoxLayout(trans_card)
        trans_layout.setSpacing(12)

        trans_layout.addLayout(self._row(
            "Whisper Model",
            self._make_whisper_combo(),
            hint="Larger models are more accurate but slower and use more RAM.",
        ))
        trans_layout.addLayout(self._row(
            "Compute Device",
            self._make_device_combo(),
            hint="'auto' uses GPU if available, otherwise CPU.",
        ))
        layout.addWidget(trans_card)

        # === Clip Settings ===
        layout.addWidget(self._section_header("Clip Defaults"))
        clip_card = QFrame()
        clip_card.setObjectName("card")
        clip_layout = QVBoxLayout(clip_card)
        clip_layout.setSpacing(12)

        self._padding_spin = QDoubleSpinBox()
        self._padding_spin.setRange(0.0, 10.0)
        self._padding_spin.setSingleStep(0.5)
        self._padding_spin.setSuffix(" s")
        self._padding_spin.setStyleSheet(self._spin_style())
        clip_layout.addLayout(self._row(
            "Start/End Padding",
            self._padding_spin,
            hint="Seconds of padding added to each clip's start and end.",
        ))

        self._min_clip_spin = QSpinBox()
        self._min_clip_spin.setRange(10, 180)
        self._min_clip_spin.setSingleStep(5)
        self._min_clip_spin.setSuffix(" s")
        self._min_clip_spin.setStyleSheet(self._spin_style())
        clip_layout.addLayout(self._row(
            "Minimum Clip Length",
            self._min_clip_spin,
            hint="Clips shorter than this will be extended or skipped.",
        ))

        self._max_clip_spin = QSpinBox()
        self._max_clip_spin.setRange(30, 600)
        self._max_clip_spin.setSingleStep(10)
        self._max_clip_spin.setSuffix(" s")
        self._max_clip_spin.setStyleSheet(self._spin_style())
        clip_layout.addLayout(self._row(
            "Maximum Clip Length",
            self._max_clip_spin,
        ))

        self._num_clips_spin = QSpinBox()
        self._num_clips_spin.setRange(1, 20)
        self._num_clips_spin.setSingleStep(1)
        self._num_clips_spin.setStyleSheet(self._spin_style())
        clip_layout.addLayout(self._row(
            "Target Clips Per Video",
            self._num_clips_spin,
        ))

        layout.addWidget(clip_card)

        # === Output ===
        layout.addWidget(self._section_header("Output"))
        out_card = QFrame()
        out_card.setObjectName("card")
        out_layout = QVBoxLayout(out_card)
        out_layout.setSpacing(12)

        dir_row = QHBoxLayout()
        self._output_dir_edit = QLineEdit()
        self._output_dir_edit.setStyleSheet(
            "background:#252540; border:1px solid #3A3A5C; border-radius:6px;"
            "padding:6px 10px; color:#E8E8F0;"
        )
        self._output_dir_edit.setPlaceholderText("Leave blank to save next to source video")
        dir_row.addWidget(self._output_dir_edit, 1)
        browse_btn = QPushButton("Browse…")
        browse_btn.setObjectName("secondaryButton")
        browse_btn.setFixedWidth(80)
        browse_btn.clicked.connect(self._browse_output_dir)
        dir_row.addWidget(browse_btn)
        out_layout.addLayout(self._row("Default Output Directory", dir_row))

        self._open_after_render = QCheckBox("Open output folder after rendering")
        self._open_after_render.setStyleSheet("color:#C0C0D8;")
        out_layout.addWidget(self._open_after_render)

        layout.addWidget(out_card)

        # === Performance ===
        layout.addWidget(self._section_header("Performance"))
        perf_card = QFrame()
        perf_card.setObjectName("card")
        perf_layout = QVBoxLayout(perf_card)
        perf_layout.setSpacing(12)

        self._threads_spin = QSpinBox()
        self._threads_spin.setRange(1, 32)
        self._threads_spin.setSingleStep(1)
        self._threads_spin.setStyleSheet(self._spin_style())
        perf_layout.addLayout(self._row(
            "FFmpeg Threads",
            self._threads_spin,
            hint="Number of CPU threads for video encoding (0 = auto).",
        ))
        layout.addWidget(perf_card)

        layout.addStretch()

        # Save / Reset buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.setObjectName("secondaryButton")
        reset_btn.clicked.connect(self._reset_defaults)
        save_btn = QPushButton("Save Settings")
        save_btn.setObjectName("primaryButton")
        save_btn.clicked.connect(self._save)
        btn_row.addWidget(reset_btn)
        btn_row.addWidget(save_btn)
        outer.addLayout(btn_row)

        self._load_settings()

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _section_header(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(
            "font-size:14px; font-weight:bold; color:#7B2FBE; "
            "padding-top:8px;"
        )
        return lbl

    def _row(self, label: str, widget, hint: str = "") -> QHBoxLayout:
        row = QHBoxLayout()
        lbl = make_label(label, bold=True)
        lbl.setFixedWidth(200)
        row.addWidget(lbl)
        if isinstance(widget, QHBoxLayout):
            row.addLayout(widget, 1)
        else:
            row.addWidget(widget, 1)
        if hint:
            hint_lbl = make_label(hint)
            hint_lbl.setStyleSheet("color:#606080; font-size:11px;")
            hint_lbl.setWordWrap(True)
            hint_lbl.setMaximumWidth(300)
            row.addWidget(hint_lbl)
        return row

    def _spin_style(self) -> str:
        return (
            "background:#252540; border:1px solid #3A3A5C; border-radius:6px;"
            "padding:4px 8px; color:#E8E8F0; min-width:80px; max-width:120px;"
        )

    def _make_whisper_combo(self) -> QComboBox:
        self._whisper_combo = QComboBox()
        self._whisper_combo.setStyleSheet(
            "background:#252540; border:1px solid #3A3A5C; border-radius:6px;"
            "padding:4px 8px; color:#E8E8F0;"
        )
        for m in WHISPER_MODELS:
            self._whisper_combo.addItem(m, m)
        self._whisper_combo.setToolTip("\n".join(
            f"{k}: {v}" for k, v in WHISPER_DESCRIPTIONS.items()
        ))
        return self._whisper_combo

    def _make_device_combo(self) -> QComboBox:
        self._device_combo = QComboBox()
        self._device_combo.setStyleSheet(
            "background:#252540; border:1px solid #3A3A5C; border-radius:6px;"
            "padding:4px 8px; color:#E8E8F0;"
        )
        for d in ["auto", "cpu", "cuda"]:
            self._device_combo.addItem(d, d)
        return self._device_combo

    def _browse_output_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Select Output Directory")
        if d:
            self._output_dir_edit.setText(d)

    # ── Persistence ─────────────────────────────────────────────────────────

    def _load_settings(self):
        from database.database import get_session
        from database.repository import SettingsRepository

        session = get_session()
        try:
            sr = SettingsRepository(session)
            whisper_model = sr.get("whisper_model", "base")
            device = sr.get("whisper_device", "auto")
            padding = float(sr.get("clip_padding", "1.0"))
            min_len = int(sr.get("min_clip_length", "30"))
            max_len = int(sr.get("max_clip_length", "90"))
            num_clips = int(sr.get("target_num_clips", "7"))
            output_dir = sr.get("output_dir", "")
            open_after = sr.get("open_after_render", "0") == "1"
            threads = int(sr.get("ffmpeg_threads", "0"))
        finally:
            session.close()

        idx = self._whisper_combo.findData(whisper_model)
        if idx >= 0:
            self._whisper_combo.setCurrentIndex(idx)

        idx = self._device_combo.findData(device)
        if idx >= 0:
            self._device_combo.setCurrentIndex(idx)

        self._padding_spin.setValue(padding)
        self._min_clip_spin.setValue(min_len)
        self._max_clip_spin.setValue(max_len)
        self._num_clips_spin.setValue(num_clips)
        self._output_dir_edit.setText(output_dir)
        self._open_after_render.setChecked(open_after)
        self._threads_spin.setValue(threads)

    def _save(self):
        from database.database import get_session
        from database.repository import SettingsRepository

        session = get_session()
        try:
            sr = SettingsRepository(session)
            sr.set("whisper_model", self._whisper_combo.currentData())
            sr.set("whisper_device", self._device_combo.currentData())
            sr.set("clip_padding", str(self._padding_spin.value()))
            sr.set("min_clip_length", str(self._min_clip_spin.value()))
            sr.set("max_clip_length", str(self._max_clip_spin.value()))
            sr.set("target_num_clips", str(self._num_clips_spin.value()))
            sr.set("output_dir", self._output_dir_edit.text())
            sr.set("open_after_render", "1" if self._open_after_render.isChecked() else "0")
            sr.set("ffmpeg_threads", str(self._threads_spin.value()))
        finally:
            session.close()

        QMessageBox.information(self, "Saved", "Settings saved successfully.")

    def _reset_defaults(self):
        self._whisper_combo.setCurrentIndex(WHISPER_MODELS.index("base"))
        self._device_combo.setCurrentIndex(0)
        self._padding_spin.setValue(1.0)
        self._min_clip_spin.setValue(30)
        self._max_clip_spin.setValue(90)
        self._num_clips_spin.setValue(7)
        self._output_dir_edit.clear()
        self._open_after_render.setChecked(False)
        self._threads_spin.setValue(0)
