"""Export history page — query and display past ExportRecord entries."""
from pathlib import Path
import subprocess
import sys

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QMessageBox
)
from PySide6.QtCore import Qt

from ui.components.widgets import SectionHeader, Divider, make_label
from utils.logging import get_logger

log = get_logger("export_history")


class ExportHistoryPage(QWidget):
    def __init__(self):
        super().__init__()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader("Export History", "All clips you've exported"))
        layout.addWidget(Divider())

        # Controls row
        ctrl = QHBoxLayout()
        self._total_label = make_label("0 exports")
        self._total_label.setStyleSheet("color:#8080A0; font-size:13px;")
        ctrl.addWidget(self._total_label)
        ctrl.addStretch()
        refresh_btn = QPushButton("Refresh")
        refresh_btn.setObjectName("secondaryButton")
        refresh_btn.clicked.connect(self.refresh)
        ctrl.addWidget(refresh_btn)
        layout.addLayout(ctrl)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        self._container = QWidget()
        self._container_layout = QVBoxLayout(self._container)
        self._container_layout.setSpacing(8)
        self._container_layout.addStretch()
        scroll.setWidget(self._container)
        layout.addWidget(scroll, 1)

    def refresh(self):
        self._clear()
        from database.database import get_session
        from database.models import ExportRecord, Project
        from sqlalchemy.orm import joinedload

        session = get_session()
        try:
            records = (
                session.query(ExportRecord)
                .options(joinedload(ExportRecord.project))
                .order_by(ExportRecord.created_at.desc())
                .limit(200)
                .all()
            )
        finally:
            session.close()

        self._total_label.setText(f"{len(records)} export{'s' if len(records) != 1 else ''}")

        if not records:
            lbl = make_label("No exports yet. Render clips and export them to see history here.")
            lbl.setStyleSheet("color:#606080; font-size:13px;")
            self._container_layout.insertWidget(0, lbl)
            return

        for i, rec in enumerate(records):
            card = ExportCard(rec)
            self._container_layout.insertWidget(i, card)

    def _clear(self):
        while self._container_layout.count() > 1:
            item = self._container_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()


class ExportCard(QFrame):
    def __init__(self, record):
        super().__init__()
        self.setObjectName("card")
        self._record = record
        self._build_ui()

    def _build_ui(self):
        layout = QHBoxLayout(self)
        layout.setSpacing(16)

        # Icon by type
        type_icon = {"single": "🎬", "all": "📦", "zip": "🗜"}.get(
            self._record.export_type, "📄"
        )
        icon_lbl = QLabel(type_icon)
        icon_lbl.setStyleSheet("font-size:24px;")
        layout.addWidget(icon_lbl)

        # Main info
        info = QVBoxLayout()
        info.setSpacing(2)

        project_name = ""
        if self._record.project:
            project_name = self._record.project.name

        title = make_label(
            f"{project_name}  –  {self._record.clip_count} clip{'s' if self._record.clip_count != 1 else ''}",
            bold=True,
        )
        title.setStyleSheet("font-size:13px; font-weight:bold;")
        info.addWidget(title)

        path_lbl = make_label(self._record.export_path)
        path_lbl.setStyleSheet("color:#8080A0; font-size:11px;")
        path_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        info.addWidget(path_lbl)

        date_str = (
            self._record.created_at.strftime("%Y-%m-%d  %H:%M")
            if self._record.created_at else "Unknown date"
        )
        meta = make_label(f"{date_str}  ·  {self._record.export_type.upper()}")
        meta.setStyleSheet("color:#606080; font-size:11px;")
        info.addWidget(meta)

        layout.addLayout(info, 1)

        # Action buttons
        exists = Path(self._record.export_path).exists()

        if exists:
            open_btn = QPushButton("Open Folder")
            open_btn.setObjectName("secondaryButton")
            open_btn.setFixedWidth(100)
            open_btn.clicked.connect(self._open_folder)
            layout.addWidget(open_btn)
        else:
            missing = make_label("File not found")
            missing.setStyleSheet("color:#E74C3C; font-size:11px;")
            layout.addWidget(missing)

    def _open_folder(self):
        path = Path(self._record.export_path)
        folder = path.parent if path.is_file() else path
        if not folder.exists():
            QMessageBox.warning(self, "Not Found", f"Folder not found:\n{folder}")
            return
        # Cross-platform folder open
        if sys.platform == "win32":
            subprocess.Popen(["explorer", str(folder)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(folder)])
        else:
            subprocess.Popen(["xdg-open", str(folder)])
