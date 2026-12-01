"""AI and application settings page."""
import keyring
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QGroupBox, QFrame
)
from PySide6.QtCore import Qt, Signal

from ui.components.widgets import SectionHeader, Divider, make_label
from utils.config import KEYRING_SERVICE
from utils.logging import get_logger

log = get_logger("settings_page")

KEY_ANTHROPIC = "anthropic_api_key"
KEY_GEMINI = "gemini_api_key"
KEY_PROVIDER = "ai_provider"
KEY_CLAUDE_MODEL = "claude_model"


class SettingsPage(QWidget):
    settings_changed = Signal()

    def __init__(self):
        super().__init__()
        self._build_ui()
        self._load_settings()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(20)

        layout.addWidget(SectionHeader("AI & Application Settings"))
        layout.addWidget(Divider())

        # Provider selection
        prov_group = QGroupBox("AI Provider")
        self._style_group(prov_group)
        prov_layout = QVBoxLayout(prov_group)

        row = QHBoxLayout()
        row.addWidget(make_label("Active Provider:", bold=True))
        self._provider_combo = QComboBox()
        self._provider_combo.addItems(["Anthropic Claude", "Google Gemini"])
        row.addWidget(self._provider_combo)
        row.addStretch()
        prov_layout.addLayout(row)

        note = make_label("⚠ AI analysis requires an API key. Transcription and video processing are free.")
        note.setWordWrap(True)
        note.setStyleSheet("color: #E67E22; font-size: 12px;")
        prov_layout.addWidget(note)
        layout.addWidget(prov_group)

        # Anthropic settings
        anthro_group = QGroupBox("Anthropic Claude")
        self._style_group(anthro_group)
        anthro_layout = QVBoxLayout(anthro_group)

        key_row = QHBoxLayout()
        key_row.addWidget(make_label("API Key:", bold=True))
        self._anthropic_key = QLineEdit()
        self._anthropic_key.setPlaceholderText("sk-ant-…")
        self._anthropic_key.setEchoMode(QLineEdit.Password)
        key_row.addWidget(self._anthropic_key, 1)
        anthro_layout.addLayout(key_row)

        model_row = QHBoxLayout()
        model_row.addWidget(make_label("Model:", bold=True))
        self._claude_model = QComboBox()
        self._claude_model.addItems([
            "claude-opus-4-5",
            "claude-sonnet-4-5",
            "claude-haiku-4-5",
        ])
        model_row.addWidget(self._claude_model)
        model_row.addStretch()
        anthro_layout.addLayout(model_row)

        self._anthro_status = make_label("")
        self._anthro_status.setStyleSheet("color: #8080A0; font-size: 12px;")
        anthro_layout.addWidget(self._anthro_status)

        btn_test_anthro = QPushButton("Test Connection")
        btn_test_anthro.setObjectName("secondaryButton")
        btn_test_anthro.clicked.connect(self._test_anthropic)
        anthro_layout.addWidget(btn_test_anthro)
        layout.addWidget(anthro_group)

        # Gemini settings
        gemini_group = QGroupBox("Google Gemini")
        self._style_group(gemini_group)
        gemini_layout = QVBoxLayout(gemini_group)

        key_row2 = QHBoxLayout()
        key_row2.addWidget(make_label("API Key:", bold=True))
        self._gemini_key = QLineEdit()
        self._gemini_key.setPlaceholderText("AIza…")
        self._gemini_key.setEchoMode(QLineEdit.Password)
        key_row2.addWidget(self._gemini_key, 1)
        gemini_layout.addLayout(key_row2)

        self._gemini_status = make_label("")
        self._gemini_status.setStyleSheet("color: #8080A0; font-size: 12px;")
        gemini_layout.addWidget(self._gemini_status)

        btn_test_gemini = QPushButton("Test Connection")
        btn_test_gemini.setObjectName("secondaryButton")
        btn_test_gemini.clicked.connect(self._test_gemini)
        gemini_layout.addWidget(btn_test_gemini)
        layout.addWidget(gemini_group)

        layout.addStretch()

        btn_save = QPushButton("Save Settings")
        btn_save.setObjectName("primaryButton")
        btn_save.clicked.connect(self._save_settings)
        layout.addWidget(btn_save)

    def _style_group(self, group: QGroupBox):
        group.setStyleSheet("""
            QGroupBox { color: #E8E8F0; font-weight: bold; border: 1px solid #1E3A5F;
                        border-radius: 8px; margin-top: 8px; padding-top: 12px; }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 4px; }
        """)

    def _load_settings(self):
        try:
            ak = keyring.get_password(KEYRING_SERVICE, KEY_ANTHROPIC) or ""
            self._anthropic_key.setText(ak)
            gk = keyring.get_password(KEYRING_SERVICE, KEY_GEMINI) or ""
            self._gemini_key.setText(gk)
        except Exception as e:
            log.warning("Could not load from keyring: %s", e)

        from database.database import get_session
        from database.repository import SettingsRepository
        session = get_session()
        try:
            sr = SettingsRepository(session)
            provider = sr.get(KEY_PROVIDER, "Anthropic Claude")
            idx = self._provider_combo.findText(provider)
            if idx >= 0:
                self._provider_combo.setCurrentIndex(idx)
            model = sr.get(KEY_CLAUDE_MODEL, "claude-opus-4-5")
            idx2 = self._claude_model.findText(model)
            if idx2 >= 0:
                self._claude_model.setCurrentIndex(idx2)
        finally:
            session.close()

    def _save_settings(self):
        try:
            keyring.set_password(KEYRING_SERVICE, KEY_ANTHROPIC, self._anthropic_key.text().strip())
            keyring.set_password(KEYRING_SERVICE, KEY_GEMINI, self._gemini_key.text().strip())
        except Exception as e:
            log.warning("Keyring save failed: %s — storing in DB instead", e)
            # Fallback to DB (less secure)
            from database.database import get_session
            from database.repository import SettingsRepository
            session = get_session()
            try:
                sr = SettingsRepository(session)
                sr.set("anthropic_key_fallback", self._anthropic_key.text().strip())
                sr.set("gemini_key_fallback", self._gemini_key.text().strip())
            finally:
                session.close()

        from database.database import get_session
        from database.repository import SettingsRepository
        session = get_session()
        try:
            sr = SettingsRepository(session)
            sr.set(KEY_PROVIDER, self._provider_combo.currentText())
            sr.set(KEY_CLAUDE_MODEL, self._claude_model.currentText())
        finally:
            session.close()

        self._anthro_status.setText("✓ Settings saved")
        self._anthro_status.setStyleSheet("color: #27AE60; font-size: 12px;")
        self.settings_changed.emit()
        log.info("Settings saved")

    def _test_anthropic(self):
        key = self._anthropic_key.text().strip()
        if not key:
            self._anthro_status.setText("⚠ Please enter an API key")
            return
        self._anthro_status.setText("Testing…")
        try:
            from ai.anthropic_provider import AnthropicProvider
            model = self._claude_model.currentText()
            p = AnthropicProvider(key, model)
            ok, msg = p.test_connection()
            if ok:
                self._anthro_status.setText(f"✓ {msg}")
                self._anthro_status.setStyleSheet("color: #27AE60; font-size: 12px;")
            else:
                self._anthro_status.setText(f"✗ {msg}")
                self._anthro_status.setStyleSheet("color: #E74C3C; font-size: 12px;")
        except Exception as e:
            self._anthro_status.setText(f"✗ {e}")
            self._anthro_status.setStyleSheet("color: #E74C3C; font-size: 12px;")

    def _test_gemini(self):
        key = self._gemini_key.text().strip()
        if not key:
            self._gemini_status.setText("⚠ Please enter an API key")
            return
        self._gemini_status.setText("Testing…")
        try:
            from ai.gemini_provider import GeminiProvider
            p = GeminiProvider(key)
            ok, msg = p.test_connection()
            if ok:
                self._gemini_status.setText(f"✓ {msg}")
                self._gemini_status.setStyleSheet("color: #27AE60; font-size: 12px;")
            else:
                self._gemini_status.setText(f"✗ {msg}")
                self._gemini_status.setStyleSheet("color: #E74C3C; font-size: 12px;")
        except Exception as e:
            self._gemini_status.setText(f"✗ {e}")
            self._gemini_status.setStyleSheet("color: #E74C3C; font-size: 12px;")

    def get_active_provider(self):
        """Return instantiated AI provider or None."""
        try:
            ak = keyring.get_password(KEYRING_SERVICE, KEY_ANTHROPIC) or ""
            gk = keyring.get_password(KEYRING_SERVICE, KEY_GEMINI) or ""
        except Exception:
            ak = gk = ""

        # Fallback to DB
        if not ak and not gk:
            from database.database import get_session
            from database.repository import SettingsRepository
            session = get_session()
            try:
                sr = SettingsRepository(session)
                ak = sr.get("anthropic_key_fallback", "")
                gk = sr.get("gemini_key_fallback", "")
            finally:
                session.close()

        from database.database import get_session
        from database.repository import SettingsRepository
        session = get_session()
        try:
            sr = SettingsRepository(session)
            provider = sr.get(KEY_PROVIDER, "Anthropic Claude")
            model = sr.get(KEY_CLAUDE_MODEL, "claude-opus-4-5")
        finally:
            session.close()

        if provider == "Anthropic Claude" and ak:
            from ai.anthropic_provider import AnthropicProvider
            return AnthropicProvider(ak, model)
        elif provider == "Google Gemini" and gk:
            from ai.gemini_provider import GeminiProvider
            return GeminiProvider(gk)
        return None
