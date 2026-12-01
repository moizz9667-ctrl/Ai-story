"""Clip library - display, edit and render selected clips."""
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QDoubleSpinBox, QLineEdit, QComboBox,
    QMessageBox, QSizePolicy
)
from PySide6.QtCore import Qt, Signal

from ui.components.widgets import SectionHeader, Divider, ScoreBadge, ProgressCard, make_label
from workers.rendering_worker import RenderingWorker
from utils.config import PROJECTS_DIR
from utils.logging import get_logger
from ui.video_player import VideoPlayer

log = get_logger("clip_library")


class ClipLibraryPage(QWidget):
    export_requested = Signal(int)  # project_id

    def __init__(self):
        super().__init__()
        self._project = None
        self._clips = []
        self._render_worker = None
        self._clip_cards = {}
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader("Clip Library", "Review and render your selected clips"))
        layout.addWidget(Divider())

        self._project_info = make_label("No project loaded")
        self._project_info.setStyleSheet("color: #8080A0; font-size: 13px;")
        layout.addWidget(self._project_info)

        # Render controls
        ctrl_row = QHBoxLayout()
        self._layout_combo = QComboBox()
        self._layout_combo.addItems(["Blur Background", "Smart Crop", "Full Screen Crop"])
        ctrl_row.addWidget(make_label("Layout:", bold=True))
        ctrl_row.addWidget(self._layout_combo)

        self._subtitle_combo = QComboBox()
        self._subtitle_combo.addItems(["Modern TikTok", "Bold Cinematic", "Classic White", "Highlighted"])
        ctrl_row.addWidget(make_label("Subtitles:", bold=True))
        ctrl_row.addWidget(self._subtitle_combo)

        btn_preview_sub = QPushButton("Preview Subtitles")
        btn_preview_sub.setObjectName("secondaryButton")
        btn_preview_sub.clicked.connect(self._preview_subtitles)
        ctrl_row.addWidget(btn_preview_sub)

        ctrl_row.addStretch()

        self._render_all_btn = QPushButton("Render All Clips")
        self._render_all_btn.setObjectName("primaryButton")
        self._render_all_btn.setEnabled(False)
        self._render_all_btn.clicked.connect(self._render_all)
        ctrl_row.addWidget(self._render_all_btn)

        layout.addLayout(ctrl_row)

        # Overall progress
        self._overall_progress = ProgressCard("Rendering Progress")
        self._overall_progress.hide()
        layout.addWidget(self._overall_progress)

        # Clips scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        self._clips_container = QWidget()
        self._clips_layout = QVBoxLayout(self._clips_container)
        self._clips_layout.setSpacing(12)
        self._clips_layout.addStretch()

        scroll.setWidget(self._clips_container)
        layout.addWidget(scroll, 1)

        # Export row
        export_row = QHBoxLayout()
        self._export_btn = QPushButton("Export All as ZIP")
        self._export_btn.setObjectName("secondaryButton")
        self._export_btn.setEnabled(False)
        self._export_btn.clicked.connect(lambda: self.export_requested.emit(self._project.id if self._project else 0))
        export_row.addStretch()
        export_row.addWidget(self._export_btn)
        layout.addLayout(export_row)

    def load_project(self, project, clips: list):
        self._project = project
        self._clips = clips
        self._clip_cards.clear()
        self._project_info.setText(f"Project: {project.name}  |  {len(clips)} clips identified")
        self._render_all_btn.setEnabled(len(clips) > 0)
        self._rebuild_clip_list()

    def _rebuild_clip_list(self):
        while self._clips_layout.count() > 1:
            item = self._clips_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self._clips:
            lbl = make_label("No clips found. Run analysis first.")
            lbl.setStyleSheet("color: #606080; font-size: 13px;")
            self._clips_layout.insertWidget(0, lbl)
            return

        source_path = Path(self._project.video_path) if self._project else None
        for i, clip in enumerate(self._clips):
            card = ClipCard(clip, i)
            card.render_requested.connect(self._render_single)
            card.delete_requested.connect(self._delete_clip)
            card.edit_requested.connect(self._open_editor)
            if source_path:
                card.load_source(source_path)
            self._clip_cards[clip.id] = card
            self._clips_layout.insertWidget(i, card)
            self._clips_layout.insertWidget(i + 1, Divider())

    def _get_layout_key(self) -> str:
        mapping = {
            "Blur Background": "blur_bg",
            "Smart Crop": "center_crop",
            "Full Screen Crop": "fullscreen",
        }
        return mapping.get(self._layout_combo.currentText(), "blur_bg")

    def _get_subtitle_style(self) -> str:
        mapping = {
            "Modern TikTok": "modern",
            "Bold Cinematic": "bold_cinematic",
            "Classic White": "classic",
            "Highlighted": "highlighted",
        }
        return mapping.get(self._subtitle_combo.currentText(), "modern")

    def _build_render_tasks(self, clip_indices=None):
        from database.database import get_session
        from database.repository import TranscriptRepository

        session = get_session()
        try:
            tr = TranscriptRepository(session)
            transcript = tr.get(self._project.id)
            segments = transcript.segments if transcript else []
        finally:
            session.close()

        project_dir = PROJECTS_DIR / str(self._project.id)
        project_dir.mkdir(parents=True, exist_ok=True)

        tasks = []
        layout = self._get_layout_key()
        sub_style = self._get_subtitle_style()

        clips = [self._clips[i] for i in clip_indices] if clip_indices else self._clips
        for clip in clips:
            safe = clip.title.replace(" ", "_")[:30] if clip.title else f"clip_{clip.clip_number}"
            out_name = f"clip_{clip.clip_number:02d}_{safe}.mp4"
            sub_name = f"clip_{clip.clip_number:02d}.srt"
            tasks.append({
                "index": clip.id,
                "source_video": self._project.video_path,
                "start": clip.start_time,
                "end": clip.end_time,
                "output_path": str(project_dir / out_name),
                "subtitle_path": str(project_dir / sub_name),
                "layout": layout,
                "all_segments": segments,
                "subtitle_style": sub_style,
            })
        return tasks

    def _preview_subtitles(self):
        from ui.subtitle_preview import SubtitlePreviewDialog
        sub_map = {"Modern TikTok": "modern", "Bold Cinematic": "bold_cinematic",
                   "Classic White": "classic", "Highlighted": "highlighted"}
        current = sub_map.get(self._subtitle_combo.currentText(), "modern")
        dlg = SubtitlePreviewDialog(current, parent=self)
        def _apply(style):
            style_names = {"modern": "Modern TikTok", "bold_cinematic": "Bold Cinematic",
                           "classic": "Classic White", "highlighted": "Highlighted"}
            idx = self._subtitle_combo.findText(style_names.get(style, "Modern TikTok"))
            if idx >= 0:
                self._subtitle_combo.setCurrentIndex(idx)
        dlg.style_selected.connect(_apply)
        dlg.exec()

    def _render_all(self):
        if not self._project or not self._clips:
            return
        tasks = self._build_render_tasks()
        self._start_rendering(tasks)

    def _render_single(self, clip_id: int):
        clip_indices = [i for i, c in enumerate(self._clips) if c.id == clip_id]
        if not clip_indices:
            return
        tasks = self._build_render_tasks(clip_indices)
        self._start_rendering(tasks)

    def _start_rendering(self, tasks: list):
        self._overall_progress.show()
        self._overall_progress.update(0, f"Preparing {len(tasks)} clips…")
        self._render_all_btn.setEnabled(False)

        self._render_worker = RenderingWorker(tasks)
        self._render_worker.clip_progress.connect(self._on_clip_progress)
        self._render_worker.clip_done.connect(self._on_clip_done)
        self._render_worker.clip_error.connect(self._on_clip_error)
        self._render_worker.all_done.connect(self._on_all_done)
        self._render_worker.start()

    def _on_clip_progress(self, clip_id: int, pct: int, msg: str):
        if clip_id in self._clip_cards:
            self._clip_cards[clip_id].set_status(f"{pct}% — {msg}")
        total = len(self._clips)
        self._overall_progress.update(pct // total, f"Rendering clip {clip_id}…")

    def _on_clip_done(self, clip_id: int, path: str):
        from database.database import get_session
        from database.repository import ClipRepository

        session = get_session()
        try:
            ClipRepository(session).update(clip_id, tiktok_path=path, render_status="done")
        finally:
            session.close()

        if clip_id in self._clip_cards:
            self._clip_cards[clip_id].set_status("✓ Rendered")
            self._clip_cards[clip_id].set_rendered(path)

    def _on_clip_error(self, clip_id: int, error: str):
        if clip_id in self._clip_cards:
            self._clip_cards[clip_id].set_status(f"✗ Error: {error[:60]}")
        log.error("Clip %d render error: %s", clip_id, error)

    def _on_all_done(self):
        self._overall_progress.update(100, "All clips rendered ✓")
        self._render_all_btn.setEnabled(True)
        self._export_btn.setEnabled(True)

    def _open_editor(self, clip_id: int):
        clip = next((c for c in self._clips if c.id == clip_id), None)
        if not clip or not self._project:
            return
        from ui.clip_editor import ClipEditorDialog
        from database.database import get_session
        from database.repository import TranscriptRepository
        session = get_session()
        try:
            tr = TranscriptRepository(session)
            transcript = tr.get(self._project.id)
            segments = transcript.segments if transcript else []
        finally:
            session.close()

        dlg = ClipEditorDialog(clip, self._project.video_path, segments, parent=self)
        dlg.clip_updated.connect(self._on_clip_updated)
        dlg.exec()

    def _on_clip_updated(self, data: dict):
        # Refresh clips from DB
        from database.database import get_session
        from database.repository import ClipRepository
        session = get_session()
        try:
            self._clips = ClipRepository(session).get_for_project(self._project.id)
        finally:
            session.close()
        self._rebuild_clip_list()

        # Re-render if requested
        if data.get("rerender"):
            self._render_single(data["clip_id"])

    def _delete_clip(self, clip_id: int):
        from database.database import get_session

        session = get_session()
        try:
            from database.models import Clip
            clip = session.get(Clip, clip_id)
            if clip:
                session.delete(clip)
                session.commit()
        finally:
            session.close()

        self._clips = [c for c in self._clips if c.id != clip_id]
        self._rebuild_clip_list()


class ClipCard(QFrame):
    render_requested = Signal(int)
    delete_requested = Signal(int)
    edit_requested = Signal(int)

    def __init__(self, clip, index: int):
        super().__init__()
        self.setObjectName("card")
        self.clip = clip
        self._player = None
        self._player_visible = False
        self._build_ui(index)

    def _build_ui(self, index: int):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        # Header row
        header = QHBoxLayout()
        num = make_label(f"#{index + 1}", bold=True, size=16)
        num.setStyleSheet("color: #7B2FBE; font-size: 16px; font-weight: bold;")
        header.addWidget(num)

        title = make_label(self.clip.title or "Untitled Clip", bold=True)
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        header.addWidget(title, 1)

        score = ScoreBadge(self.clip.overall_score)
        header.addWidget(score)
        layout.addLayout(header)

        # Timestamps and duration
        dur = self.clip.end_time - self.clip.start_time
        ts = make_label(
            f"⏱ {_fmt(self.clip.start_time)} → {_fmt(self.clip.end_time)}  ({dur:.1f}s)"
        )
        ts.setStyleSheet("color: #A0A0C0; font-size: 12px;")
        layout.addWidget(ts)

        # Score breakdown
        scores = QHBoxLayout()
        for label, val in [
            ("Suspense", self.clip.suspense_score),
            ("Emotional", self.clip.emotional_score),
            ("Shock", self.clip.shock_score),
            ("TikTok", self.clip.tiktok_score),
        ]:
            sb = make_label(f"{label}: {val:.0f}")
            sb.setStyleSheet("color: #8080A0; font-size: 11px; margin-right: 12px;")
            scores.addWidget(sb)
        scores.addStretch()
        layout.addLayout(scores)

        # Selection reason
        if self.clip.selection_reason:
            reason = make_label(self.clip.selection_reason[:200])
            reason.setWordWrap(True)
            reason.setStyleSheet("color: #A0C0A0; font-size: 12px; font-style: italic;")
            layout.addWidget(reason)

        # Collapsible preview player
        self._player_container = QFrame()
        self._player_container.hide()
        pc_layout = QVBoxLayout(self._player_container)
        pc_layout.setContentsMargins(0, 4, 0, 4)
        self._player = VideoPlayer(
            loop_start=self.clip.start_time,
            loop_end=self.clip.end_time,
        )
        self._player.setMinimumHeight(220)
        pc_layout.addWidget(self._player)
        layout.addWidget(self._player_container)

        # Status + actions
        action_row = QHBoxLayout()
        self._status_label = make_label("Pending")
        self._status_label.setStyleSheet("color: #8080A0; font-size: 12px;")
        action_row.addWidget(self._status_label, 1)

        btn_preview = QPushButton("▶ Preview")
        btn_preview.setObjectName("secondaryButton")
        btn_preview.setFixedWidth(90)
        btn_preview.clicked.connect(self._toggle_preview)

        btn_edit = QPushButton("Edit")
        btn_edit.setObjectName("secondaryButton")
        btn_edit.setFixedWidth(60)
        btn_edit.clicked.connect(lambda: self.edit_requested.emit(self.clip.id))

        btn_render = QPushButton("Render")
        btn_render.setObjectName("secondaryButton")
        btn_render.setFixedWidth(70)
        btn_render.clicked.connect(lambda: self.render_requested.emit(self.clip.id))

        btn_del = QPushButton("Delete")
        btn_del.setObjectName("dangerButton")
        btn_del.setFixedWidth(60)
        btn_del.clicked.connect(lambda: self.delete_requested.emit(self.clip.id))

        action_row.addWidget(btn_preview)
        action_row.addWidget(btn_edit)
        action_row.addWidget(btn_render)
        action_row.addWidget(btn_del)
        layout.addLayout(action_row)

    def load_source(self, source_path: Path):
        if self._player and source_path.exists():
            self._player.load(source_path)
            self._player.set_region(self.clip.start_time, self.clip.end_time)

    def _toggle_preview(self):
        if self._player_container.isHidden():
            self._player_container.show()
            self._player.seek_to(self.clip.start_time)
        else:
            self._player.stop()
            self._player_container.hide()

    def set_status(self, text: str):
        self._status_label.setText(text)

    def set_rendered(self, path: str):
        self._status_label.setText(f"✓ Ready: {Path(path).name}")
        self._status_label.setStyleSheet("color: #27AE60; font-size: 12px;")


def _fmt(seconds: float) -> str:
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"
