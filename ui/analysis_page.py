"""Analysis page - transcription + AI analysis workflow."""
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QComboBox, QSpinBox, QSlider, QGroupBox, QScrollArea
)
from PySide6.QtCore import Qt, Signal

from ui.components.widgets import SectionHeader, Divider, ProgressCard, make_label
from workers.transcription_worker import TranscriptionWorker
from workers.analysis_worker import AnalysisWorker
from utils.logging import get_logger

log = get_logger("analysis_page")


class AnalysisPage(QWidget):
    analysis_complete = Signal(int)   # project_id
    error_occurred = Signal(str)      # error message for toast

    def __init__(self, ai_provider_factory):
        super().__init__()
        self.get_provider = ai_provider_factory
        self._project = None
        self._transcript = None
        self._trans_worker = None
        self._analysis_worker = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader("Analyze Video", "Transcribe and find the best moments"))
        layout.addWidget(Divider())

        # Project info
        self._project_info = make_label("No project loaded")
        self._project_info.setStyleSheet("color: #8080A0; font-size: 13px;")
        layout.addWidget(self._project_info)

        # Settings group
        settings_group = QGroupBox("Analysis Settings")
        settings_group.setStyleSheet("""
            QGroupBox { color: #E8E8F0; font-weight: bold; border: 1px solid #1E3A5F;
                        border-radius: 8px; margin-top: 8px; padding-top: 12px; }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 4px; }
        """)
        sg_layout = QVBoxLayout(settings_group)

        # Whisper model
        row1 = QHBoxLayout()
        row1.addWidget(make_label("Whisper Model:", bold=True))
        self._model_combo = QComboBox()
        self._model_combo.addItems(["tiny", "base", "small", "medium"])
        self._model_combo.setCurrentText("base")
        self._model_combo.setToolTip("Larger = more accurate but slower")
        row1.addWidget(self._model_combo)
        row1.addStretch()
        sg_layout.addLayout(row1)

        # Clip count
        row2 = QHBoxLayout()
        row2.addWidget(make_label("Number of Clips:", bold=True))
        self._clip_count = QSpinBox()
        self._clip_count.setRange(3, 20)
        self._clip_count.setValue(10)
        row2.addWidget(self._clip_count)
        row2.addStretch()
        sg_layout.addLayout(row2)

        # Duration range
        row3 = QHBoxLayout()
        row3.addWidget(make_label("Min Duration (s):", bold=True))
        self._min_dur = QSpinBox()
        self._min_dur.setRange(10, 60)
        self._min_dur.setValue(30)
        row3.addWidget(self._min_dur)
        row3.addWidget(make_label("Max Duration (s):", bold=True))
        self._max_dur = QSpinBox()
        self._max_dur.setRange(20, 120)
        self._max_dur.setValue(60)
        row3.addWidget(self._max_dur)
        row3.addStretch()
        sg_layout.addLayout(row3)

        # Selection style
        row4 = QHBoxLayout()
        row4.addWidget(make_label("Selection Style:", bold=True))
        self._style_combo = QComboBox()
        self._style_combo.addItems([
            "All interesting moments",
            "Maximum suspense",
            "Shocking twists",
            "Emotional moments",
            "Betrayal and revenge",
            "Family drama",
        ])
        row4.addWidget(self._style_combo)
        row4.addStretch()
        sg_layout.addLayout(row4)

        # Min score slider
        row5 = QHBoxLayout()
        row5.addWidget(make_label("Min AI Score:", bold=True))
        self._score_slider = QSlider(Qt.Horizontal)
        self._score_slider.setRange(0, 100)
        self._score_slider.setValue(50)
        self._score_slider.setTickInterval(10)
        self._score_value_label = make_label("50")
        self._score_slider.valueChanged.connect(lambda v: self._score_value_label.setText(str(v)))
        row5.addWidget(self._score_slider, 1)
        row5.addWidget(self._score_value_label)
        sg_layout.addLayout(row5)

        layout.addWidget(settings_group)

        # Progress cards
        self._trans_progress = ProgressCard("Step 1: Transcription")
        self._analysis_progress = ProgressCard("Step 2: AI Story Analysis")
        layout.addWidget(self._trans_progress)
        layout.addWidget(self._analysis_progress)

        # Status
        self._status_label = make_label("")
        self._status_label.setStyleSheet("color: #8080A0; font-size: 13px;")
        layout.addWidget(self._status_label)

        layout.addStretch()

        # Buttons
        btn_row = QHBoxLayout()
        self._start_btn = QPushButton("Start Analysis")
        self._start_btn.setObjectName("primaryButton")
        self._start_btn.setEnabled(False)
        self._start_btn.clicked.connect(self._start_transcription)

        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.setObjectName("secondaryButton")
        self._cancel_btn.setEnabled(False)
        self._cancel_btn.clicked.connect(self._cancel)

        btn_row.addWidget(self._start_btn)
        btn_row.addWidget(self._cancel_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

    def load_project(self, project):
        self._project = project
        self._transcript = None
        self._project_info.setText(
            f"Project: {project.name}  |  Video: {Path(project.video_path).name}"
        )
        self._start_btn.setEnabled(True)
        self._trans_progress.reset()
        self._analysis_progress.reset()
        self._status_label.setText("")

    def _start_transcription(self):
        if not self._project:
            return
        self._start_btn.setEnabled(False)
        self._cancel_btn.setEnabled(True)

        model = self._model_combo.currentText()
        self._trans_worker = TranscriptionWorker(
            Path(self._project.video_path),
            self._project.id,
            model,
        )
        self._trans_worker.progress.connect(self._trans_progress.update)
        self._trans_worker.finished.connect(self._on_transcription_done)
        self._trans_worker.error.connect(self._on_error)
        self._trans_worker.start()
        self._status_label.setText("Transcribing audio…")

    def _on_transcription_done(self, result):
        from database.database import get_session
        from database.repository import TranscriptRepository, ProjectRepository

        self._transcript = result
        session = get_session()
        try:
            tr = TranscriptRepository(session)
            tr.save(self._project.id, result.full_text, result.segments_to_list(result.segments))
            pr = ProjectRepository(session)
            pr.update_status(self._project.id, "analyzing")
        finally:
            session.close()

        self._trans_progress.update(100, "Transcription saved ✓")
        self._status_label.setText("Starting AI analysis…")
        self._start_analysis()

    def _start_analysis(self):
        provider = self.get_provider()
        if not provider:
            self._on_error("No AI provider configured. Please add an API key in AI Settings.")
            return

        settings = {
            "num_clips": self._clip_count.value(),
            "min_duration": self._min_dur.value(),
            "max_duration": self._max_dur.value(),
            "selection_style": self._style_combo.currentText(),
            "min_score": self._score_slider.value(),
        }

        self._analysis_worker = AnalysisWorker(
            provider=provider,
            transcript_text=self._transcript.full_text,
            segments=TranscriptionResult_to_list(self._transcript),
            video_duration=self._project.duration or 3600,
            settings=settings,
        )
        self._analysis_worker.progress.connect(self._analysis_progress.update)
        self._analysis_worker.story_ready.connect(self._on_story_ready)
        self._analysis_worker.clips_ready.connect(self._on_clips_ready)
        self._analysis_worker.error.connect(self._on_error)
        self._analysis_worker.start()

    def _on_story_ready(self, story_ctx):
        from database.database import get_session
        from database.models import StorySummary

        session = get_session()
        try:
            existing = session.query(StorySummary).filter_by(project_id=self._project.id).first()
            if existing:
                session.delete(existing)
            ss = StorySummary(
                project_id=self._project.id,
                main_characters=story_ctx.main_characters,
                relationships=story_ctx.relationships,
                main_conflict=story_ctx.main_conflict,
                secrets=story_ctx.secrets,
                progression=story_ctx.progression,
                turning_points=story_ctx.turning_points,
                final_revelation=story_ctx.final_revelation,
                raw_summary=story_ctx.raw_summary,
            )
            session.add(ss)
            session.commit()
        finally:
            session.close()
        self._status_label.setText("Story analyzed. Selecting suspenseful moments…")

    def _on_clips_ready(self, clips):
        from database.database import get_session
        from database.repository import ClipRepository, ProjectRepository

        session = get_session()
        try:
            clip_data = []
            for c in clips:
                clip_data.append({
                    "title": c.title,
                    "start_time": c.start_time,
                    "end_time": c.end_time,
                    "hook": c.hook,
                    "story_context": c.story_context,
                    "selection_reason": c.selection_reason,
                    "transcript_excerpt": c.transcript_excerpt,
                    "suspense_score": c.suspense_score,
                    "emotional_score": c.emotional_score,
                    "shock_score": c.shock_score,
                    "curiosity_score": c.curiosity_score,
                    "context_score": c.context_score,
                    "tiktok_score": c.tiktok_score,
                    "overall_score": c.overall_score,
                })
            cr = ClipRepository(session)
            cr.save_many(self._project.id, clip_data)
            pr = ProjectRepository(session)
            pr.update_status(self._project.id, "ready")
        finally:
            session.close()

        self._analysis_progress.update(100, f"Found {len(clips)} clips ✓")
        self._status_label.setText(f"Analysis complete! {len(clips)} clips identified.")
        self._cancel_btn.setEnabled(False)
        self._start_btn.setEnabled(True)
        self.analysis_complete.emit(self._project.id)

    def _on_error(self, msg: str):
        self._status_label.setText(f"⚠ Error: {msg}")
        self._status_label.setStyleSheet("color: #E74C3C; font-size: 13px;")
        self._start_btn.setEnabled(True)
        self._cancel_btn.setEnabled(False)
        log.error("Analysis error: %s", msg)
        self.error_occurred.emit(msg)

    def _cancel(self):
        for w in [self._trans_worker, self._analysis_worker]:
            if w and w.isRunning():
                w.cancel()
                w.wait(3000)
        self._status_label.setText("Cancelled.")
        self._start_btn.setEnabled(True)
        self._cancel_btn.setEnabled(False)


def TranscriptionResult_to_list(result) -> list[dict]:
    return [{"start": s.start, "end": s.end, "text": s.text} for s in result.segments]
