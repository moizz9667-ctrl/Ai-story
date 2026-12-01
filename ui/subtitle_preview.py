"""Subtitle style preview dialog."""
from pathlib import Path
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
    QComboBox, QLabel, QFrame, QWidget
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter, QFont, QPen

from ui.components.widgets import make_label
from utils.logging import get_logger

log = get_logger("subtitle_preview")

PREVIEW_STYLES = {
    "modern": {
        "font_size": 18, "color": "#FFFFFF", "bg": "#80000000",
        "outline": 1, "bold": False, "italic": False,
    },
    "bold_cinematic": {
        "font_size": 22, "color": "#FFFFFF", "bg": "transparent",
        "outline": 3, "bold": True, "italic": False,
    },
    "classic": {
        "font_size": 16, "color": "#FFFFFF", "bg": "transparent",
        "outline": 2, "bold": False, "italic": False,
    },
    "highlighted": {
        "font_size": 18, "color": "#00FFFF", "bg": "transparent",
        "outline": 2, "bold": True, "italic": False,
    },
}

SAMPLE_TEXT = "She didn't know\nthat he had been lying\nthis whole time."


class SubtitlePreviewWidget(QFrame):
    """Shows a mock 9:16 phone frame with subtitle overlay."""
    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self._style = "modern"
        self.setMinimumSize(220, 390)
        self.setMaximumSize(220, 390)

    def set_style(self, style: str):
        self._style = style
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Phone-like frame
        painter.setBrush(QColor("#0A0A1A"))
        painter.setPen(QPen(QColor("#7B2FBE"), 2))
        painter.drawRoundedRect(2, 2, self.width() - 4, self.height() - 4, 12, 12)

        # Fake video content
        painter.setBrush(QColor("#1A2A3A"))
        painter.setPen(Qt.NoPen)
        painter.drawRect(10, 30, self.width() - 20, self.height() - 60)

        # Fake story image
        painter.setBrush(QColor("#243040"))
        painter.drawRect(10, 50, self.width() - 20, 200)
        painter.setPen(QColor("#4A6080"))
        painter.setFont(QFont("Arial", 8))
        painter.drawText(painter.viewport(), Qt.AlignCenter, "[ Story Video ]")

        # Subtitle area background
        style = PREVIEW_STYLES.get(self._style, PREVIEW_STYLES["modern"])
        y_pos = self.height() - 100

        if style["bg"] != "transparent":
            # Parse #AARRGGBB or #RRGGBB
            bg = style["bg"]
            if len(bg) == 9:  # #AARRGGBB
                a = int(bg[1:3], 16)
                r = int(bg[3:5], 16)
                g = int(bg[5:7], 16)
                b = int(bg[7:9], 16)
                painter.setBrush(QColor(r, g, b, a))
                painter.setPen(Qt.NoPen)
                painter.drawRect(10, y_pos - 10, self.width() - 20, 90)

        # Draw subtitle text
        font = QFont("Arial", style["font_size"] // 2)
        font.setBold(style["bold"])
        font.setItalic(style["italic"])
        painter.setFont(font)

        color = QColor(style["color"])
        outline_color = QColor("#000000")
        outline = style["outline"] // 2 or 1

        # Draw outline
        painter.setPen(QPen(outline_color, outline))
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx or dy:
                    painter.drawText(
                        10 + dx, y_pos + dy, self.width() - 20, 90,
                        Qt.AlignCenter | Qt.TextWordWrap,
                        SAMPLE_TEXT,
                    )
        # Draw text
        painter.setPen(QPen(color))
        painter.drawText(
            10, y_pos, self.width() - 20, 90,
            Qt.AlignCenter | Qt.TextWordWrap,
            SAMPLE_TEXT,
        )

        painter.end()


class SubtitlePreviewDialog(QDialog):
    style_selected = Signal(str)

    def __init__(self, current_style: str = "modern", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Subtitle Style Preview")
        self.setFixedSize(700, 480)
        self._current = current_style
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        layout.addWidget(make_label("Choose Subtitle Style", bold=True, size=18))

        # Style picker
        row = QHBoxLayout()
        row.addWidget(make_label("Style:", bold=True))
        self._style_combo = QComboBox()
        self._style_combo.addItems(["modern", "bold_cinematic", "classic", "highlighted"])
        idx = self._style_combo.findText(self._current)
        if idx >= 0:
            self._style_combo.setCurrentIndex(idx)
        self._style_combo.currentTextChanged.connect(self._on_style_changed)
        row.addWidget(self._style_combo)
        row.addStretch()
        layout.addLayout(row)

        # Previews — show all 4 side by side
        previews = QHBoxLayout()
        previews.setSpacing(16)
        self._preview_widgets = {}
        for style in ["modern", "bold_cinematic", "classic", "highlighted"]:
            col = QVBoxLayout()
            lbl = make_label(style.replace("_", " ").title())
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet("color: #A0A0C0; font-size: 11px;")
            pw = SubtitlePreviewWidget()
            pw.set_style(style)
            col.addWidget(lbl)
            col.addWidget(pw)
            self._preview_widgets[style] = pw
            previews.addLayout(col)
        layout.addLayout(previews)

        # Buttons
        btns = QHBoxLayout()
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("secondaryButton")
        btn_cancel.clicked.connect(self.reject)
        btn_apply = QPushButton("Apply Style")
        btn_apply.setObjectName("primaryButton")
        btn_apply.clicked.connect(self._apply)
        btns.addWidget(btn_cancel)
        btns.addStretch()
        btns.addWidget(btn_apply)
        layout.addLayout(btns)

    def _on_style_changed(self, style: str):
        self._current = style

    def _apply(self):
        self.style_selected.emit(self._current)
        self.accept()
