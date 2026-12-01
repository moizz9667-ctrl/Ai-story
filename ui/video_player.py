"""Embedded video player widget using Qt Multimedia."""
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QSlider, QLabel, QFrame, QSizePolicy
)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtCore import Qt, QUrl, Signal, QTimer
from PySide6.QtGui import QIcon

from utils.logging import get_logger

log = get_logger("video_player")


class VideoPlayer(QFrame):
    """Embeddable video player with play/pause, seek, and loop-region support."""
    position_changed = Signal(float)   # current position in seconds
    duration_changed = Signal(float)

    def __init__(self, loop_start: float = None, loop_end: float = None):
        super().__init__()
        self.setObjectName("card")
        self._loop_start = loop_start
        self._loop_end = loop_end
        self._duration = 0.0
        self._seeking = False
        self._build_ui()
        self._setup_player()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Video surface
        self._video_widget = QVideoWidget()
        self._video_widget.setMinimumHeight(200)
        self._video_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._video_widget.setStyleSheet("background: #000;")
        layout.addWidget(self._video_widget, 1)

        # Seek slider
        self._seek_slider = QSlider(Qt.Horizontal)
        self._seek_slider.setRange(0, 1000)
        self._seek_slider.sliderPressed.connect(self._on_seek_start)
        self._seek_slider.sliderReleased.connect(self._on_seek_end)
        self._seek_slider.sliderMoved.connect(self._on_seek_move)
        layout.addWidget(self._seek_slider)

        # Loop region markers
        if self._loop_start is not None:
            self._region_label = QLabel()
            self._region_label.setStyleSheet("color: #7B2FBE; font-size: 11px;")
            layout.addWidget(self._region_label)

        # Controls row
        ctrl = QHBoxLayout()
        ctrl.setSpacing(8)

        self._play_btn = QPushButton("▶")
        self._play_btn.setFixedSize(36, 36)
        self._play_btn.setStyleSheet(
            "QPushButton { background: #7B2FBE; color: white; border-radius: 18px; font-size: 14px; }"
            "QPushButton:hover { background: #9B40D8; }"
        )
        self._play_btn.clicked.connect(self._toggle_play)

        self._stop_btn = QPushButton("■")
        self._stop_btn.setFixedSize(32, 32)
        self._stop_btn.setStyleSheet(
            "QPushButton { background: #2A2A4A; color: white; border-radius: 4px; font-size: 12px; }"
            "QPushButton:hover { background: #3A3A6A; }"
        )
        self._stop_btn.clicked.connect(self._stop)

        # Loop button
        self._loop_btn = QPushButton("↺")
        self._loop_btn.setFixedSize(32, 32)
        self._loop_btn.setCheckable(True)
        self._loop_btn.setStyleSheet(
            "QPushButton { background: #2A2A4A; color: white; border-radius: 4px; font-size: 14px; }"
            "QPushButton:checked { background: #7B2FBE; color: white; }"
            "QPushButton:hover { background: #3A3A6A; }"
        )
        self._loop_btn.setToolTip("Loop clip region")

        self._pos_label = QLabel("00:00")
        self._pos_label.setStyleSheet("color: #A0A0C0; font-size: 12px; min-width: 40px;")

        self._dur_label = QLabel("/ 00:00")
        self._dur_label.setStyleSheet("color: #606080; font-size: 12px;")

        # Volume
        self._vol_slider = QSlider(Qt.Horizontal)
        self._vol_slider.setRange(0, 100)
        self._vol_slider.setValue(80)
        self._vol_slider.setFixedWidth(80)
        self._vol_slider.valueChanged.connect(lambda v: self._audio_output.setVolume(v / 100.0))
        vol_icon = QLabel("🔊")
        vol_icon.setStyleSheet("font-size: 12px;")

        ctrl.addWidget(self._play_btn)
        ctrl.addWidget(self._stop_btn)
        ctrl.addWidget(self._loop_btn)
        ctrl.addWidget(self._pos_label)
        ctrl.addWidget(self._dur_label)
        ctrl.addStretch()
        ctrl.addWidget(vol_icon)
        ctrl.addWidget(self._vol_slider)
        layout.addLayout(ctrl)

    def _setup_player(self):
        self._player = QMediaPlayer()
        self._audio_output = QAudioOutput()
        self._audio_output.setVolume(0.8)
        self._player.setAudioOutput(self._audio_output)
        self._player.setVideoOutput(self._video_widget)

        self._player.playbackStateChanged.connect(self._on_state_changed)
        self._player.positionChanged.connect(self._on_position_changed)
        self._player.durationChanged.connect(self._on_duration_changed)
        self._player.errorOccurred.connect(lambda e, s: log.warning("Player error: %s %s", e, s))

    def load(self, path: Path):
        self._player.setSource(QUrl.fromLocalFile(str(path)))
        self._play_btn.setEnabled(True)
        if self._loop_start is not None and hasattr(self, '_region_label'):
            self._region_label.setText(
                f"Clip region: {_fmt(self._loop_start)} → {_fmt(self._loop_end)}"
            )

    def set_region(self, start: float, end: float):
        self._loop_start = start
        self._loop_end = end
        if hasattr(self, '_region_label'):
            self._region_label.setText(f"Clip region: {_fmt(start)} → {_fmt(end)}")

    def _toggle_play(self):
        if self._player.playbackState() == QMediaPlayer.PlayingState:
            self._player.pause()
        else:
            if self._loop_start is not None:
                self._player.setPosition(int(self._loop_start * 1000))
            self._player.play()

    def _stop(self):
        self._player.stop()
        if self._loop_start is not None:
            self._player.setPosition(int(self._loop_start * 1000))

    def _on_state_changed(self, state):
        if state == QMediaPlayer.PlayingState:
            self._play_btn.setText("⏸")
        else:
            self._play_btn.setText("▶")

    def _on_position_changed(self, pos_ms: int):
        if self._seeking:
            return
        pos_s = pos_ms / 1000.0
        self.position_changed.emit(pos_s)
        self._pos_label.setText(_fmt(pos_s))

        if self._duration > 0:
            self._seek_slider.setValue(int(pos_ms / (self._duration * 1000) * 1000))

        # Loop region enforcement
        if self._loop_btn.isChecked() and self._loop_end is not None:
            if pos_s >= self._loop_end:
                self._player.setPosition(int((self._loop_start or 0) * 1000))

    def _on_duration_changed(self, dur_ms: int):
        self._duration = dur_ms / 1000.0
        self.duration_changed.emit(self._duration)
        self._dur_label.setText(f"/ {_fmt(self._duration)}")

    def _on_seek_start(self):
        self._seeking = True

    def _on_seek_move(self, value: int):
        if self._duration > 0:
            pos_s = value / 1000.0 * self._duration
            self._pos_label.setText(_fmt(pos_s))

    def _on_seek_end(self):
        value = self._seek_slider.value()
        if self._duration > 0:
            pos_ms = int(value / 1000.0 * self._duration * 1000)
            self._player.setPosition(pos_ms)
        self._seeking = False

    def seek_to(self, seconds: float):
        self._player.setPosition(int(seconds * 1000))

    def stop(self):
        self._player.stop()

    def cleanup(self):
        self._player.stop()
        self._player.setSource(QUrl())


def _fmt(seconds: float) -> str:
    if seconds is None:
        return "00:00"
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"
