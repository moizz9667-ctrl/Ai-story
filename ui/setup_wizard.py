"""First-run setup wizard: FFmpeg check, Whisper model download, API key."""
import sys
import threading
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QProgressBar, QStackedWidget, QFrame,
    QWidget
)
from PySide6.QtCore import Qt, Signal, QThread, QTimer
from PySide6.QtGui import QFont, QPixmap

from utils.ffmpeg_utils import check_ffmpeg
from utils.config import KEYRING_SERVICE, APP_NAME, APP_VERSION
from ui.components.widgets import make_label
from utils.logging import get_logger

log = get_logger("setup_wizard")


class ModelDownloadWorker(QThread):
    progress = Signal(str)
    finished = Signal()
    error = Signal(str)

    def __init__(self, model_size: str):
        super().__init__()
        self.model_size = model_size

    def run(self):
        try:
            self.progress.emit(f"Downloading Whisper {self.model_size} model…")
            from faster_whisper import WhisperModel
            # This triggers the download
            WhisperModel(self.model_size, device="cpu", compute_type="int8")
            self.finished.emit()
        except Exception as e:
            self.error.emit(str(e))


class SetupWizard(QDialog):
    setup_complete = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} — First-Time Setup")
        self.setFixedSize(600, 500)
        self.setModal(True)
        self._download_worker = None
        self._build_ui()
        self._go_to(0)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Header strip
        header = QFrame()
        header.setStyleSheet("background: #7B2FBE; padding: 20px;")
        header.setFixedHeight(80)
        header_layout = QHBoxLayout(header)
        title = QLabel(f"🎬  {APP_NAME}")
        title.setStyleSheet("color: white; font-size: 20px; font-weight: bold;")
        subtitle = QLabel(f"v{APP_VERSION} — Setup")
        subtitle.setStyleSheet("color: rgba(255,255,255,0.7); font-size: 13px;")
        vl = QVBoxLayout()
        vl.addWidget(title)
        vl.addWidget(subtitle)
        header_layout.addLayout(vl)
        layout.addWidget(header)

        # Step indicators
        self._step_bar = QLabel()
        self._step_bar.setAlignment(Qt.AlignCenter)
        self._step_bar.setStyleSheet("color: #8080A0; font-size: 12px; padding: 8px;")
        layout.addWidget(self._step_bar)

        # Page stack
        self._stack = QStackedWidget()
        layout.addWidget(self._stack, 1)

        self._page_welcome = self._make_welcome()
        self._page_ffmpeg = self._make_ffmpeg()
        self._page_whisper = self._make_whisper()
        self._page_api = self._make_api()
        self._page_done = self._make_done()

        for p in [self._page_welcome, self._page_ffmpeg, self._page_whisper,
                  self._page_api, self._page_done]:
            self._stack.addWidget(p)

        # Nav buttons
        nav = QHBoxLayout()
        nav.setContentsMargins(24, 8, 24, 16)
        self._back_btn = QPushButton("Back")
        self._back_btn.setObjectName("secondaryButton")
        self._back_btn.clicked.connect(self._back)

        self._next_btn = QPushButton("Next →")
        self._next_btn.setObjectName("primaryButton")
        self._next_btn.clicked.connect(self._next)

        self._skip_btn = QPushButton("Skip for now")
        self._skip_btn.setObjectName("secondaryButton")
        self._skip_btn.clicked.connect(self._skip)

        nav.addWidget(self._back_btn)
        nav.addWidget(self._skip_btn)
        nav.addStretch()
        nav.addWidget(self._next_btn)
        layout.addLayout(nav)

        self._current = 0

    # --- Page builders ---
    def _make_welcome(self):
        p = QWidget()
        l = QVBoxLayout(p)
        l.setContentsMargins(40, 24, 40, 24)
        l.setSpacing(16)
        l.addWidget(make_label("Welcome to StoryClip AI!", bold=True, size=22))
        desc = make_label(
            "This wizard will help you configure the app.\n\n"
            "StoryClip AI analyzes long story videos, identifies the most suspenseful moments, "
            "and exports TikTok-ready clips.\n\n"
            "You will need:\n"
            "  • FFmpeg installed and in PATH\n"
            "  • An Anthropic Claude or Google Gemini API key\n"
            "  • A one-time Whisper model download (~150 MB)"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #A0A0C0; font-size: 14px; line-height: 1.6;")
        l.addWidget(desc)
        l.addStretch()
        return p

    def _make_ffmpeg(self):
        p = QWidget()
        l = QVBoxLayout(p)
        l.setContentsMargins(40, 24, 40, 24)
        l.setSpacing(12)
        l.addWidget(make_label("Step 1: FFmpeg", bold=True, size=18))

        self._ffmpeg_status = make_label("Checking FFmpeg…")
        self._ffmpeg_status.setWordWrap(True)
        self._ffmpeg_status.setStyleSheet("color: #E8E8F0; font-size: 13px;")
        l.addWidget(self._ffmpeg_status)

        self._ffmpeg_detail = make_label("")
        self._ffmpeg_detail.setWordWrap(True)
        self._ffmpeg_detail.setStyleSheet("color: #8080A0; font-size: 12px;")
        l.addWidget(self._ffmpeg_detail)

        install_note = make_label(
            "If FFmpeg is not found:\n"
            "  Windows: Download from ffmpeg.org → extract → add bin/ to PATH\n"
            "  Linux:   sudo apt install ffmpeg\n"
            "  macOS:   brew install ffmpeg"
        )
        install_note.setWordWrap(True)
        install_note.setStyleSheet("color: #A0C0A0; font-size: 12px; padding: 12px; "
                                   "background: #0D1B2A; border-radius: 8px;")
        l.addWidget(install_note)

        btn_recheck = QPushButton("Re-check FFmpeg")
        btn_recheck.setObjectName("secondaryButton")
        btn_recheck.clicked.connect(self._check_ffmpeg)
        btn_recheck.setFixedWidth(160)
        l.addWidget(btn_recheck)
        l.addStretch()
        return p

    def _make_whisper(self):
        p = QWidget()
        l = QVBoxLayout(p)
        l.setContentsMargins(40, 24, 40, 24)
        l.setSpacing(12)
        l.addWidget(make_label("Step 2: Whisper Model", bold=True, size=18))

        desc = make_label("Select a Whisper model for speech transcription.")
        desc.setStyleSheet("color: #A0A0C0; font-size: 13px;")
        l.addWidget(desc)

        row = QHBoxLayout()
        row.addWidget(make_label("Model size:", bold=True))
        self._whisper_combo = QComboBox()
        self._whisper_combo.addItems(["tiny (75MB, fastest)", "base (145MB, recommended)",
                                       "small (465MB, accurate)", "medium (1.5GB, best)"])
        self._whisper_combo.setCurrentIndex(1)
        row.addWidget(self._whisper_combo)
        row.addStretch()
        l.addLayout(row)

        sizes_note = make_label(
            "tiny: fast, good for clear audio\n"
            "base: recommended for most story videos\n"
            "small: better accuracy, slower\n"
            "medium: best quality, needs 4+ GB RAM"
        )
        sizes_note.setStyleSheet("color: #8080A0; font-size: 12px;")
        l.addWidget(sizes_note)

        self._whisper_progress = QProgressBar()
        self._whisper_progress.setRange(0, 0)  # indeterminate
        self._whisper_progress.hide()
        l.addWidget(self._whisper_progress)

        self._whisper_status = make_label("")
        self._whisper_status.setStyleSheet("color: #A0A0C0; font-size: 13px;")
        l.addWidget(self._whisper_status)

        self._download_btn = QPushButton("Download Model Now")
        self._download_btn.setObjectName("primaryButton")
        self._download_btn.setFixedWidth(200)
        self._download_btn.clicked.connect(self._download_whisper)
        l.addWidget(self._download_btn)
        l.addStretch()
        return p

    def _make_api(self):
        p = QWidget()
        l = QVBoxLayout(p)
        l.setContentsMargins(40, 24, 40, 24)
        l.setSpacing(12)
        l.addWidget(make_label("Step 3: AI API Key", bold=True, size=18))

        desc = make_label(
            "Enter your Anthropic Claude API key to enable story analysis.\n"
            "You can also use Google Gemini, or skip and add it later."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #A0A0C0; font-size: 13px;")
        l.addWidget(desc)

        row1 = QHBoxLayout()
        row1.addWidget(make_label("Provider:", bold=True))
        self._api_provider = QComboBox()
        self._api_provider.addItems(["Anthropic Claude", "Google Gemini"])
        row1.addWidget(self._api_provider)
        row1.addStretch()
        l.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(make_label("API Key:", bold=True))
        self._api_key_edit = QLineEdit()
        self._api_key_edit.setPlaceholderText("sk-ant-… or AIza…")
        self._api_key_edit.setEchoMode(QLineEdit.Password)
        row2.addWidget(self._api_key_edit)
        l.addLayout(row2)

        self._api_status = make_label("")
        self._api_status.setStyleSheet("color: #8080A0; font-size: 12px;")
        l.addWidget(self._api_status)

        btn_test = QPushButton("Test Connection")
        btn_test.setObjectName("secondaryButton")
        btn_test.setFixedWidth(160)
        btn_test.clicked.connect(self._test_api)
        l.addWidget(btn_test)

        note = make_label("⚠ AI analysis will incur API charges (~$0.01–0.10 per video)")
        note.setStyleSheet("color: #E67E22; font-size: 12px;")
        l.addWidget(note)
        l.addStretch()
        return p

    def _make_done(self):
        p = QWidget()
        l = QVBoxLayout(p)
        l.setContentsMargins(40, 40, 40, 24)
        l.setAlignment(Qt.AlignCenter)
        l.setSpacing(16)
        icon = QLabel("✅")
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("font-size: 48px;")
        l.addWidget(icon)
        l.addWidget(make_label("Setup Complete!", bold=True, size=22))
        sub = make_label(
            "StoryClip AI is ready to use.\n\n"
            "Start by clicking '+ New Project' and uploading your video."
        )
        sub.setWordWrap(True)
        sub.setAlignment(Qt.AlignCenter)
        sub.setStyleSheet("color: #A0A0C0; font-size: 14px;")
        l.addWidget(sub)
        l.addStretch()
        return p

    # --- Navigation ---
    def _go_to(self, index: int):
        self._current = index
        self._stack.setCurrentIndex(index)
        steps = ["Welcome", "FFmpeg", "Whisper", "API Key", "Done"]
        indicators = []
        for i, s in enumerate(steps):
            if i < index:
                indicators.append(f"✓ {s}")
            elif i == index:
                indicators.append(f"● {s}")
            else:
                indicators.append(f"○ {s}")
        self._step_bar.setText("   ".join(indicators))

        self._back_btn.setVisible(index > 0 and index < 4)
        self._skip_btn.setVisible(index in (1, 2, 3))
        self._next_btn.setText("Finish" if index == 4 else "Next →")

        if index == 1:
            self._check_ffmpeg()

    def _next(self):
        if self._current == 4:
            self._finish()
        elif self._current < 4:
            self._go_to(self._current + 1)

    def _back(self):
        if self._current > 0:
            self._go_to(self._current - 1)

    def _skip(self):
        self._go_to(self._current + 1)

    def _finish(self):
        from database.database import get_session
        from database.repository import SettingsRepository
        session = get_session()
        try:
            SettingsRepository(session).set("setup_complete", "1")
        finally:
            session.close()
        self.setup_complete.emit()
        self.accept()

    # --- FFmpeg check ---
    def _check_ffmpeg(self):
        ok, msg = check_ffmpeg()
        if ok:
            self._ffmpeg_status.setText("✅ FFmpeg is installed and ready.")
            self._ffmpeg_status.setStyleSheet("color: #27AE60; font-size: 14px; font-weight: bold;")
            self._ffmpeg_detail.setText(msg[:80])
        else:
            self._ffmpeg_status.setText("❌ FFmpeg not found.")
            self._ffmpeg_status.setStyleSheet("color: #E74C3C; font-size: 14px; font-weight: bold;")
            self._ffmpeg_detail.setText("Please install FFmpeg and restart the application.")

    # --- Whisper download ---
    def _download_whisper(self):
        size_map = {"tiny": "tiny", "base": "base", "small": "small", "medium": "medium"}
        text = self._whisper_combo.currentText().split()[0]
        model_size = size_map.get(text, "base")

        self._download_btn.setEnabled(False)
        self._whisper_progress.show()
        self._whisper_status.setText(f"Downloading {model_size} model…")

        self._download_worker = ModelDownloadWorker(model_size)
        self._download_worker.progress.connect(lambda m: self._whisper_status.setText(m))
        self._download_worker.finished.connect(self._on_download_done)
        self._download_worker.error.connect(self._on_download_error)
        self._download_worker.start()

    def _on_download_done(self):
        self._whisper_progress.hide()
        self._whisper_status.setText("✅ Model downloaded and ready.")
        self._whisper_status.setStyleSheet("color: #27AE60; font-size: 13px;")
        self._download_btn.setEnabled(True)

    def _on_download_error(self, msg: str):
        self._whisper_progress.hide()
        self._whisper_status.setText(f"❌ Download failed: {msg[:100]}")
        self._whisper_status.setStyleSheet("color: #E74C3C; font-size: 13px;")
        self._download_btn.setEnabled(True)

    # --- API test ---
    def _test_api(self):
        key = self._api_key_edit.text().strip()
        if not key:
            self._api_status.setText("⚠ Enter an API key first")
            return
        provider_name = self._api_provider.currentText()
        self._api_status.setText("Testing…")
        try:
            if provider_name == "Anthropic Claude":
                from ai.anthropic_provider import AnthropicProvider
                p = AnthropicProvider(key)
            else:
                from ai.gemini_provider import GeminiProvider
                p = GeminiProvider(key)
            ok, msg = p.test_connection()
            if ok:
                self._api_status.setText(f"✅ {msg}")
                self._api_status.setStyleSheet("color: #27AE60; font-size: 12px;")
                self._save_api_key(key, provider_name)
            else:
                self._api_status.setText(f"❌ {msg}")
                self._api_status.setStyleSheet("color: #E74C3C; font-size: 12px;")
        except Exception as e:
            self._api_status.setText(f"❌ {e}")
            self._api_status.setStyleSheet("color: #E74C3C; font-size: 12px;")

    def _save_api_key(self, key: str, provider: str):
        try:
            import keyring
            from utils.config import KEYRING_SERVICE
            service_key = "anthropic_api_key" if "Claude" in provider else "gemini_api_key"
            keyring.set_password(KEYRING_SERVICE, service_key, key)
        except Exception as e:
            log.warning("Keyring save failed: %s", e)
        from database.database import get_session
        from database.repository import SettingsRepository
        session = get_session()
        try:
            SettingsRepository(session).set("ai_provider", provider)
        finally:
            session.close()


def should_show_wizard() -> bool:
    from database.database import get_session
    from database.repository import SettingsRepository
    session = get_session()
    try:
        return SettingsRepository(session).get("setup_complete", "0") != "1"
    finally:
        session.close()
