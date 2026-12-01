"""Reusable UI widgets."""
from PySide6.QtWidgets import (
    QLabel, QFrame, QVBoxLayout, QHBoxLayout, QPushButton,
    QProgressBar, QWidget, QSizePolicy, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, QTimer, QRect, QSize
from PySide6.QtGui import (
    QFont, QColor, QPainter, QPen, QLinearGradient,
    QPainterPath, QBrush, QPalette
)


# ─── Stat card ────────────────────────────────────────────────────────────────

class StatCard(QFrame):
    """Animated stat tile with gradient accent top-border."""

    ACCENT_COLORS = [
        ("#8B35D6", "#4ECDC4"),   # purple → teal
        ("#4ECDC4", "#44A3A0"),   # teal
        ("#22C55E", "#16A34A"),   # green
        ("#F59E0B", "#D97706"),   # amber
    ]
    _counter = 0

    def __init__(self, title: str, value: str = "0", icon: str = ""):
        super().__init__()
        self.setObjectName("statCard")
        self.setMinimumHeight(110)

        idx = StatCard._counter % len(StatCard.ACCENT_COLORS)
        StatCard._counter += 1
        self._c1, self._c2 = StatCard.ACCENT_COLORS[idx]

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 22, 20, 16)
        layout.setSpacing(4)

        self._value_label = QLabel(value)
        self._value_label.setObjectName("statValue")
        self._value_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        self._title_label = QLabel(f"{icon}  {title}" if icon else title)
        self._title_label.setObjectName("statLabel")
        self._title_label.setAlignment(Qt.AlignLeft)

        layout.addWidget(self._value_label)
        layout.addWidget(self._title_label)
        layout.addStretch()

        # Subtle shadow
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 80))
        shadow.setOffset(0, 4)
        self.setGraphicsEffect(shadow)

    def set_value(self, value: str):
        self._value_label.setText(value)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        # Gradient top accent bar
        grad = QLinearGradient(0, 0, self.width(), 0)
        grad.setColorAt(0, QColor(self._c1))
        grad.setColorAt(1, QColor(self._c2))
        p.setBrush(QBrush(grad))
        p.setPen(Qt.NoPen)
        path = QPainterPath()
        r = self.rect()
        path.addRoundedRect(r.x(), r.y(), r.width(), 3, 1, 1)
        p.drawPath(path)
        p.end()


# ─── Score badge ──────────────────────────────────────────────────────────────

class ScoreBadge(QLabel):
    def __init__(self, score: float):
        text = f"{score:.0f}"
        super().__init__(text)
        self.setAlignment(Qt.AlignCenter)
        self.setFixedSize(QSize(52, 26))
        self.setFont(QFont("Segoe UI", 10, QFont.Bold))
        if score >= 80:
            self.setObjectName("highScore")
        elif score >= 55:
            self.setObjectName("scoreBadge")
        else:
            self.setObjectName("lowScore")


# ─── Progress card ────────────────────────────────────────────────────────────

class ProgressCard(QFrame):
    def __init__(self, title: str = "Processing"):
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(16, 14, 16, 14)

        hdr = QHBoxLayout()
        self._title = QLabel(title)
        self._title.setObjectName("sectionTitle")
        self._pct_label = QLabel("0%")
        self._pct_label.setStyleSheet(
            "color:#8B35D6; font-size:12px; font-weight:700;"
        )
        hdr.addWidget(self._title)
        hdr.addStretch()
        hdr.addWidget(self._pct_label)

        self._status = QLabel("Waiting…")
        self._status.setStyleSheet("color:#5A5A8A; font-size:12px;")

        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._bar.setTextVisible(False)
        self._bar.setFixedHeight(6)

        layout.addLayout(hdr)
        layout.addWidget(self._status)
        layout.addWidget(self._bar)

    def update(self, percent: int, message: str):
        self._bar.setValue(percent)
        self._pct_label.setText(f"{percent}%")
        self._status.setText(message)

    def reset(self):
        self._bar.setValue(0)
        self._pct_label.setText("0%")
        self._status.setText("Waiting…")


# ─── Section header ───────────────────────────────────────────────────────────

class SectionHeader(QWidget):
    """Page title with coloured accent bar on the left."""

    def __init__(self, title: str, subtitle: str = ""):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 4)
        layout.setSpacing(14)

        # Accent bar
        bar = QFrame()
        bar.setFixedWidth(4)
        bar.setMinimumHeight(44)
        bar.setStyleSheet(
            "background: qlineargradient(x1:0,y1:0,x2:0,y2:1,"
            "stop:0 #A855F7, stop:1 #4ECDC4);"
            "border-radius:2px;"
        )
        layout.addWidget(bar)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)

        t = QLabel(title)
        t.setObjectName("pageTitle")
        text_col.addWidget(t)

        if subtitle:
            s = QLabel(subtitle)
            s.setStyleSheet("color:#4A4A72; font-size:13px;")
            text_col.addWidget(s)

        layout.addLayout(text_col, 1)


# ─── Divider ──────────────────────────────────────────────────────────────────

class Divider(QFrame):
    def __init__(self):
        super().__init__()
        self.setFrameShape(QFrame.HLine)
        self.setFixedHeight(1)
        self.setStyleSheet("background-color:#1E1E3A; border:none;")


# ─── make_label ───────────────────────────────────────────────────────────────

def make_label(text: str, style: str = "", bold: bool = False, size: int = 0) -> QLabel:
    lbl = QLabel(text)
    css = style
    if bold:
        css += "font-weight:700;"
    if size:
        css += f"font-size:{size}px;"
    if css:
        lbl.setStyleSheet(css)
    return lbl
