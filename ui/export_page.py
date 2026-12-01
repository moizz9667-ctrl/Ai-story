"""Export history and export controls."""
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QFileDialog, QMessageBox, QScrollArea
)
from PySide6.QtCore import Signal

from ui.components.widgets import SectionHeader, Divider, make_label
from core.export_manager import export_clip, export_all_as_zip
from utils.logging import get_logger

log = get_logger("export_page")


class ExportPage(QWidget):
    def __init__(self):
        super().__init__()
        self._project = None
        self._clips = []
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader("Export", "Export your clips"))
        layout.addWidget(Divider())

        self._info_label = make_label("No project loaded")
        self._info_label.setStyleSheet("color: #8080A0;")
        layout.addWidget(self._info_label)

        btn_row = QHBoxLayout()
        self._export_all_btn = QPushButton("Export All Clips")
        self._export_all_btn.setObjectName("primaryButton")
        self._export_all_btn.setEnabled(False)
        self._export_all_btn.clicked.connect(self._export_all)

        self._export_zip_btn = QPushButton("Export as ZIP")
        self._export_zip_btn.setObjectName("secondaryButton")
        self._export_zip_btn.setEnabled(False)
        self._export_zip_btn.clicked.connect(self._export_zip)

        btn_row.addWidget(self._export_all_btn)
        btn_row.addWidget(self._export_zip_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self._status_label = make_label("")
        layout.addWidget(self._status_label)

        layout.addStretch()

    def load_project(self, project, clips: list):
        self._project = project
        self._clips = [c for c in clips if c.tiktok_path and Path(c.tiktok_path).exists()]
        count = len(self._clips)
        self._info_label.setText(f"Project: {project.name}  |  {count} rendered clips ready for export")
        self._export_all_btn.setEnabled(count > 0)
        self._export_zip_btn.setEnabled(count > 0)

    def _export_all(self):
        output_dir = QFileDialog.getExistingDirectory(self, "Select Export Folder", "")
        if not output_dir:
            return
        out = Path(output_dir)
        exported = 0
        for clip in self._clips:
            try:
                export_clip(Path(clip.tiktok_path), out, clip.title or f"clip_{clip.clip_number}", clip.clip_number)
                exported += 1
            except Exception as e:
                log.error("Export clip %d failed: %s", clip.id, e)
        self._status_label.setText(f"✓ Exported {exported}/{len(self._clips)} clips to {out}")
        self._status_label.setStyleSheet("color: #27AE60;")
        self._record_export(str(out), "all", exported)

    def _export_zip(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save ZIP", f"{self._project.name}_clips.zip", "ZIP Files (*.zip)"
        )
        if not path:
            return
        zip_path = Path(path)
        clip_data = [(Path(c.tiktok_path), c.title or f"clip_{c.clip_number}", c.clip_number)
                     for c in self._clips]
        try:
            export_all_as_zip(clip_data, zip_path)
            self._status_label.setText(f"✓ ZIP exported: {zip_path.name}")
            self._status_label.setStyleSheet("color: #27AE60;")
            self._record_export(str(zip_path), "zip", len(clip_data))
        except Exception as e:
            self._status_label.setText(f"✗ Export failed: {e}")
            self._status_label.setStyleSheet("color: #E74C3C;")

    def _record_export(self, path: str, export_type: str, count: int):
        from database.database import get_session
        from database.models import ExportRecord
        session = get_session()
        try:
            record = ExportRecord(
                project_id=self._project.id,
                export_path=path,
                export_type=export_type,
                clip_count=count,
            )
            session.add(record)
            session.commit()
        finally:
            session.close()
