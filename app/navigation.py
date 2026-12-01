"""Navigation sidebar."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFrame
)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QFont, QColor, QPainter, QLinearGradient, QBrush, QPainterPath


NAV_ITEMS = [
    ("dashboard",      "Dashboard",      "⬛"),
    ("new_project",    "New Project",    "＋"),
    ("projects",       "My Projects",    "▤"),
    ("clips",          "Clip Library",   "⟂"),
    ("transcript",     "Transcript",     "☰"),
    ("story",          "Story Summary",  "✦"),
    ("ai_settings",    "AI Settings",    "◈"),
    ("export_history", "Export History", "↑"),
    ("app_settings",   "Settings",       "⚙"),
]

# Richer emoji that render well on most systems
NAV_ITEMS = [
    ("dashboard",      "Dashboard",      "🏠"),
    ("new_project",    "New Project",    "✦"),
    ("projects",       "My Projects",    "📁"),
    ("clips",          "Clip Library",   "✂"),
    ("transcript",     "Transcript",     "📄"),
    ("story",          "Story Summary",  "📖"),
    ("ai_settings",    "AI Settings",    "🤖"),
    ("export_history", "Export History", "📤"),
    ("app_settings",   "Settings",       "⚙"),
]


class _LogoWidget(QWidget):
    """Custom-painted logo with gradient text effect."""
    def __init__(self):
        super().__init__()
        self.setFixedHeight(72)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        # Gradient icon circle
        cx, cy, r = self.width() // 2, 26, 18
        grad = QLinearGradient(cx - r, cy - r, cx + r, cy + r)
        grad.setColorAt(0, QColor("#A855F7"))
        grad.setColorAt(1, QColor("#4ECDC4"))
        p.setBrush(QBrush(grad))
        p.setPen(Qt.NoPen)
        p.drawEllipse(cx - r, cy - r, r * 2, r * 2)

        # Icon glyph in circle
        p.setPen(QColor("#FFFFFF"))
        f = QFont("Segoe UI", 14)
        f.setBold(True)
        p.setFont(f)
        p.drawText(cx - r, cy - r, r * 2, r * 2, Qt.AlignCenter, "S")

        # App name below
        p.setPen(QColor("#E8E8F4"))
        f2 = QFont("Segoe UI", 12)
        f2.setBold(True)
        f2.setLetterSpacing(QFont.AbsoluteSpacing, 0.5)
        p.setFont(f2)
        p.drawText(0, cy + r + 2, self.width(), 20, Qt.AlignCenter, "StoryClip AI")
        p.end()


class NavigationSidebar(QWidget):
    page_changed = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(210)
        self._buttons = {}
        self._active = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 16, 10, 20)
        layout.setSpacing(2)

        # Logo
        layout.addWidget(_LogoWidget())
        layout.addSpacing(12)

        # Thin separator
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background:#1E1E3A; border:none;")
        layout.addWidget(sep)
        layout.addSpacing(10)

        # Nav items
        for page_id, label, icon in NAV_ITEMS:
            btn = QPushButton(f"  {icon}   {label}")
            btn.setObjectName("navButton")
            btn.setCheckable(False)
            btn.setMinimumHeight(40)
            btn.clicked.connect(lambda checked, pid=page_id: self._on_click(pid))
            self._buttons[page_id] = btn
            layout.addWidget(btn)

        layout.addStretch()

        # Bottom separator
        sep2 = QFrame()
        sep2.setFixedHeight(1)
        sep2.setStyleSheet("background:#1E1E3A; border:none;")
        layout.addWidget(sep2)
        layout.addSpacing(8)

        # Version
        ver = QLabel("v1.0.0  ·  StoryClip")
        ver.setStyleSheet(
            "color:#2E2E5A; font-size:10px; letter-spacing:0.5px;"
        )
        ver.setAlignment(Qt.AlignCenter)
        layout.addWidget(ver)

    def _on_click(self, page_id: str):
        self.set_active(page_id)
        self.page_changed.emit(page_id)

    def set_active(self, page_id: str):
        if self._active and self._active in self._buttons:
            self._buttons[self._active].setProperty("active", False)
            self._buttons[self._active].style().unpolish(self._buttons[self._active])
            self._buttons[self._active].style().polish(self._buttons[self._active])
        self._active = page_id
        if page_id in self._buttons:
            self._buttons[page_id].setProperty("active", True)
            self._buttons[page_id].style().unpolish(self._buttons[page_id])
            self._buttons[page_id].style().polish(self._buttons[page_id])
