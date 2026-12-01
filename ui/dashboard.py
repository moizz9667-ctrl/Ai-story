"""Dashboard page."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QScrollArea, QFrame, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import (
    QColor, QPainter, QLinearGradient, QBrush, QFont,
    QPainterPath, QPen
)
from ui.components.widgets import StatCard, SectionHeader, Divider, make_label


class _HeroBanner(QWidget):
    """Gradient welcome banner."""
    def __init__(self):
        super().__init__()
        self.setFixedHeight(100)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(28, 0, 28, 0)

        text = QVBoxLayout()
        text.setSpacing(4)
        h = QLabel("Welcome back")
        h.setStyleSheet(
            "font-size:22px; font-weight:800; color:#FFFFFF; background:transparent;"
        )
        sub = QLabel("Your AI-powered TikTok story clip studio")
        sub.setStyleSheet(
            "font-size:13px; color:rgba(200,180,255,0.75); background:transparent;"
        )
        text.addStretch()
        text.addWidget(h)
        text.addWidget(sub)
        text.addStretch()
        layout.addLayout(text, 1)

        btn = QPushButton("+ New Project")
        btn.setObjectName("primaryButton")
        btn.setFixedWidth(150)
        self.new_btn = btn
        layout.addWidget(btn)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0, 0, self.width(), self.height(), 16, 16)
        grad = QLinearGradient(0, 0, self.width(), self.height())
        grad.setColorAt(0, QColor("#2D1060"))
        grad.setColorAt(0.5, QColor("#1A0A45"))
        grad.setColorAt(1, QColor("#0A1A3A"))
        p.fillPath(path, QBrush(grad))
        # Subtle glow dot top-right
        g2 = QLinearGradient(self.width() - 100, 0, self.width(), 100)
        g2.setColorAt(0, QColor(168, 85, 247, 60))
        g2.setColorAt(1, QColor(78, 205, 196, 0))
        p.fillPath(path, QBrush(g2))
        p.end()


class DashboardPage(QWidget):
    new_project_clicked = Signal()
    open_project_clicked = Signal(int)

    def __init__(self):
        super().__init__()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(20)

        # Hero banner
        self._hero = _HeroBanner()
        self._hero.new_btn.clicked.connect(self.new_project_clicked)
        layout.addWidget(self._hero)

        # Stats row
        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)
        self._stat_projects = StatCard("Projects",       "0", "")
        self._stat_videos   = StatCard("Videos Analyzed","0", "")
        self._stat_clips    = StatCard("Clips Generated", "0", "")
        self._stat_exports  = StatCard("Exports",         "0", "")
        for card in [self._stat_projects, self._stat_videos,
                     self._stat_clips, self._stat_exports]:
            stats_row.addWidget(card)
        layout.addLayout(stats_row)

        # Recent projects header
        hdr = QHBoxLayout()
        recent_lbl = QLabel("Recent Projects")
        recent_lbl.setStyleSheet(
            "font-size:16px; font-weight:700; color:#E8E8F4;"
        )
        hdr.addWidget(recent_lbl)
        hdr.addStretch()
        see_all = QPushButton("See all →")
        see_all.setObjectName("secondaryButton")
        see_all.setFixedWidth(90)
        see_all.clicked.connect(lambda: self.open_project_clicked.emit(0))
        hdr.addWidget(see_all)
        layout.addLayout(hdr)

        # Scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self._recent_container = QWidget()
        self._recent_layout = QVBoxLayout(self._recent_container)
        self._recent_layout.setSpacing(8)
        self._recent_layout.addStretch()

        scroll.setWidget(self._recent_container)
        layout.addWidget(scroll, 1)

    def refresh(self, projects: list, stats: dict):
        self._stat_projects.set_value(str(stats.get("projects", 0)))
        self._stat_videos.set_value(str(stats.get("videos", 0)))
        self._stat_clips.set_value(str(stats.get("clips", 0)))
        self._stat_exports.set_value(str(stats.get("exports", 0)))

        # Rebuild list
        while self._recent_layout.count() > 1:
            item = self._recent_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not projects:
            empty = QLabel("No projects yet. Click '+ New Project' to get started.")
            empty.setStyleSheet("color:#3A3A6A; font-size:13px; padding:20px;")
            empty.setAlignment(Qt.AlignCenter)
            self._recent_layout.insertWidget(0, empty)
        else:
            for i, p in enumerate(projects[:8]):
                card = _ProjectRow(p)
                card.open_clicked.connect(self.open_project_clicked)
                self._recent_layout.insertWidget(i, card)


class _ProjectRow(QFrame):
    open_clicked = Signal(int)

    STATUS_COLORS = {
        "new":          ("#4A4A6A", "New"),
        "transcribing": ("#B45309", "Transcribing…"),
        "analyzing":    ("#7C3AED", "Analyzing…"),
        "ready":        ("#166534", "Ready"),
        "exported":     ("#1E40AF", "Exported"),
    }

    def __init__(self, project):
        super().__init__()
        self.setObjectName("card")
        self.project_id = project.id
        self.setCursor(Qt.PointingHandCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(14)

        # Colour dot
        status = project.status or "new"
        dot_color, status_text = self.STATUS_COLORS.get(status, ("#4A4A6A", status.capitalize()))
        dot = QLabel("●")
        dot.setStyleSheet(f"color:{dot_color}; font-size:10px;")
        dot.setFixedWidth(12)
        layout.addWidget(dot)

        # Info
        info = QVBoxLayout()
        info.setSpacing(2)

        name = QLabel(project.name)
        name.setStyleSheet("font-weight:700; font-size:14px; color:#E8E8F4;")
        info.addWidget(name)

        meta_parts = [status_text]
        if project.duration:
            m, s = divmod(int(project.duration), 60)
            h, m = divmod(m, 60)
            meta_parts.append(f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}")
        if project.created_at:
            meta_parts.append(project.created_at.strftime("%b %d, %Y"))

        meta = QLabel("  ·  ".join(meta_parts))
        meta.setStyleSheet("color:#4A4A72; font-size:11px;")
        info.addWidget(meta)

        layout.addLayout(info, 1)

        btn = QPushButton("Open")
        btn.setObjectName("secondaryButton")
        btn.setFixedWidth(72)
        btn.clicked.connect(lambda: self.open_clicked.emit(self.project_id))
        layout.addWidget(btn)
