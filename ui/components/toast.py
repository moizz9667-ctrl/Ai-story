"""Non-blocking toast notification overlay."""
from PySide6.QtWidgets import QLabel, QWidget, QHBoxLayout, QApplication
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QRect, Property
from PySide6.QtGui import QColor


LEVEL_STYLES = {
    "info":    ("background:#1E3A5F; border-left:4px solid #4ECDC4;", "ℹ"),
    "success": ("background:#1A3A2A; border-left:4px solid #27AE60;", "✓"),
    "warning": ("background:#3A2A10; border-left:4px solid #E67E22;", "⚠"),
    "error":   ("background:#3A1010; border-left:4px solid #E74C3C;", "✗"),
}


class Toast(QWidget):
    def __init__(self, parent: QWidget, message: str, level: str = "info", duration_ms: int = 3000):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)

        style, icon = LEVEL_STYLES.get(level, LEVEL_STYLES["info"])

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        inner = QWidget()
        inner.setStyleSheet(
            f"{style} color:#E8E8F0; border-radius:8px; padding:10px 16px; font-size:13px;"
        )
        inner_layout = QHBoxLayout(inner)
        inner_layout.setSpacing(10)

        icon_lbl = QLabel(icon)
        icon_lbl.setStyleSheet("font-size:16px; background:transparent; border:none;")
        msg_lbl = QLabel(message)
        msg_lbl.setStyleSheet("background:transparent; border:none;")
        msg_lbl.setWordWrap(True)

        inner_layout.addWidget(icon_lbl)
        inner_layout.addWidget(msg_lbl, 1)
        layout.addWidget(inner)

        self.adjustSize()
        self._position()

        # Fade-out timer
        QTimer.singleShot(duration_ms, self._fade_out)

    def _position(self):
        parent = self.parent()
        if parent:
            pw, ph = parent.width(), parent.height()
            w, h = max(self.width(), 320), self.height()
            self.setGeometry(pw - w - 24, ph - h - 24, w, h)

    def _fade_out(self):
        self.anim = QPropertyAnimation(self, b"windowOpacity")
        self.anim.setDuration(400)
        self.anim.setStartValue(1.0)
        self.anim.setEndValue(0.0)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.finished.connect(self.close)
        self.anim.start()


class ToastManager:
    """Manages stacked toasts on a parent widget."""
    def __init__(self, parent: QWidget):
        self._parent = parent
        self._active: list[Toast] = []

    def show(self, message: str, level: str = "info", duration_ms: int = 3500):
        t = Toast(self._parent, message, level, duration_ms)
        # Stack above previous toasts
        offset = sum(60 for t2 in self._active if t2.isVisible())
        geo = t.geometry()
        t.setGeometry(geo.x(), geo.y() - offset, geo.width(), geo.height())
        self._active = [t2 for t2 in self._active if t2.isVisible()]
        self._active.append(t)
        t.show()

    def info(self, msg: str):    self.show(msg, "info")
    def success(self, msg: str): self.show(msg, "success")
    def warning(self, msg: str): self.show(msg, "warning")
    def error(self, msg: str):   self.show(msg, "error")
