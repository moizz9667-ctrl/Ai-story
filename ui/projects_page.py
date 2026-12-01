"""My Projects page."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QMessageBox
)
from PySide6.QtCore import Signal

from ui.components.widgets import SectionHeader, Divider, make_label
from utils.logging import get_logger

log = get_logger("projects_page")


class ProjectsPage(QWidget):
    open_project = Signal(int)
    new_project = Signal()

    def __init__(self):
        super().__init__()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        header_row = QHBoxLayout()
        header_row.addWidget(SectionHeader("My Projects", "All your StoryClip projects"))
        header_row.addStretch()
        btn_new = QPushButton("+ New Project")
        btn_new.setObjectName("primaryButton")
        btn_new.clicked.connect(self.new_project)
        header_row.addWidget(btn_new)
        layout.addLayout(header_row)
        layout.addWidget(Divider())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        self._container = QWidget()
        self._container_layout = QVBoxLayout(self._container)
        self._container_layout.setSpacing(10)
        self._container_layout.addStretch()

        scroll.setWidget(self._container)
        layout.addWidget(scroll, 1)

    def refresh(self, projects: list):
        while self._container_layout.count() > 1:
            item = self._container_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not projects:
            lbl = make_label("No projects yet.")
            lbl.setStyleSheet("color: #606080; font-size: 13px;")
            self._container_layout.insertWidget(0, lbl)
            return

        for i, p in enumerate(projects):
            card = _ProjectCard(p)
            card.open_clicked.connect(self.open_project)
            card.delete_clicked.connect(self._delete_project)
            self._container_layout.insertWidget(i, card)

    def _delete_project(self, project_id: int):
        reply = QMessageBox.question(
            self, "Delete Project",
            "Are you sure you want to delete this project? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            from database.database import get_session
            from database.repository import ProjectRepository
            session = get_session()
            try:
                ProjectRepository(session).delete(project_id)
            finally:
                session.close()
            self.open_project.emit(0)  # signal parent to refresh


class _ProjectCard(QFrame):
    open_clicked = Signal(int)
    delete_clicked = Signal(int)

    def __init__(self, project):
        super().__init__()
        self.setObjectName("card")
        self.project_id = project.id

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)

        icon = QLabel("🎬")
        icon.setFixedWidth(32)
        layout.addWidget(icon)

        info = QVBoxLayout()
        name = make_label(project.name, bold=True, size=14)
        name.setStyleSheet("font-weight: bold; font-size: 14px;")
        path = make_label(project.video_path, size=12)
        path.setStyleSheet("color: #606080; font-size: 12px;")
        status_text = f"Status: {project.status.capitalize()}  |  Created: {project.created_at.strftime('%Y-%m-%d %H:%M')}"
        if project.duration:
            m, s = divmod(int(project.duration), 60)
            h, m = divmod(m, 60)
            dur = f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
            status_text += f"  |  Duration: {dur}"
        status_lbl = make_label(status_text)
        status_lbl.setStyleSheet("color: #8080A0; font-size: 12px;")

        info.addWidget(name)
        info.addWidget(path)
        info.addWidget(status_lbl)
        layout.addLayout(info, 1)

        btn_open = QPushButton("Open")
        btn_open.setObjectName("secondaryButton")
        btn_open.setFixedWidth(80)
        btn_open.clicked.connect(lambda: self.open_clicked.emit(self.project_id))

        btn_del = QPushButton("Delete")
        btn_del.setObjectName("dangerButton")
        btn_del.setFixedWidth(70)
        btn_del.clicked.connect(lambda: self.delete_clicked.emit(self.project_id))

        layout.addWidget(btn_open)
        layout.addWidget(btn_del)
