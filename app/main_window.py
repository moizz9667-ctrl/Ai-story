"""Main application window."""
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QStackedWidget,
    QMessageBox, QStatusBar, QLabel
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QShortcut, QKeySequence

from app.navigation import NavigationSidebar
from ui.dashboard import DashboardPage
from ui.upload_page import UploadPage
from ui.analysis_page import AnalysisPage
from ui.clip_library import ClipLibraryPage
from ui.settings_page import SettingsPage
from ui.projects_page import ProjectsPage
from ui.export_page import ExportPage
from ui.export_history_page import ExportHistoryPage
from ui.app_settings_page import AppSettingsPage
from ui.transcript_viewer import TranscriptViewerPage
from ui.story_summary_page import StorySummaryPage
from ui.components.toast import ToastManager
from database.database import get_session, init_db
from database.repository import ProjectRepository, ClipRepository
from utils.ffmpeg_utils import check_ffmpeg
from utils.config import APP_NAME, APP_VERSION
from utils.logging import get_logger, setup_logging

log = get_logger("main_window")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        setup_logging()
        init_db()

        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)

        self._current_project_id = None

        self._check_ffmpeg()
        self._build_ui()

        # Toast manager (must be after _build_ui so self is fully laid out)
        self._toast = ToastManager(self)

        self._refresh_dashboard()
        self._setup_shortcuts()
        self._setup_statusbar()
        QTimer.singleShot(200, self._maybe_show_wizard)

    def _check_ffmpeg(self):
        ok, msg = check_ffmpeg()
        if not ok:
            QMessageBox.critical(
                self, "FFmpeg Not Found",
                f"FFmpeg is required but not found:\n{msg}\n\n"
                "Please install FFmpeg and add it to your PATH."
            )

    def _build_ui(self):
        central = QWidget()
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        self._nav = NavigationSidebar()
        self._nav.page_changed.connect(self._navigate)
        main_layout.addWidget(self._nav)

        # Content stack
        self._stack = QStackedWidget()
        self._stack.setObjectName("contentArea")
        main_layout.addWidget(self._stack, 1)

        # Create pages
        session = get_session()

        self._dashboard = DashboardPage()
        self._dashboard.new_project_clicked.connect(lambda: self._navigate("new_project"))
        self._dashboard.open_project_clicked.connect(self._open_project)

        self._upload_page = UploadPage(session)
        self._upload_page.project_created.connect(self._on_project_created)

        self._settings_page = SettingsPage()

        self._analysis_page = AnalysisPage(lambda: self._settings_page.get_active_provider())
        self._analysis_page.analysis_complete.connect(self._on_analysis_complete)
        self._analysis_page.error_occurred.connect(lambda msg: self._toast.error(f"Analysis failed: {msg[:80]}"))

        self._clip_library = ClipLibraryPage()
        self._clip_library.export_requested.connect(self._on_export_requested)

        self._projects_page = ProjectsPage()
        self._projects_page.open_project.connect(self._open_project)
        self._projects_page.new_project.connect(lambda: self._navigate("new_project"))

        self._export_page = ExportPage()
        self._export_history_page = ExportHistoryPage()
        self._app_settings_page = AppSettingsPage()
        self._transcript_page = TranscriptViewerPage()
        self._story_summary_page = StorySummaryPage()

        # Map page IDs to widget indices
        self._pages = {
            "dashboard":    self._dashboard,
            "new_project":  self._upload_page,
            "projects":     self._projects_page,
            "clips":        self._clip_library,
            "ai_settings":  self._settings_page,
            "export":       self._export_page,
            "export_history": self._export_history_page,
            "app_settings": self._app_settings_page,
            "transcript":   self._transcript_page,
            "story":        self._story_summary_page,
            "analysis":     self._analysis_page,
        }

        for page in [
            self._dashboard, self._upload_page, self._projects_page,
            self._clip_library, self._settings_page, self._export_page,
            self._export_history_page, self._app_settings_page,
            self._transcript_page, self._story_summary_page,
            self._analysis_page,
        ]:
            self._stack.addWidget(page)

        self._navigate("dashboard")

    def toast(self) -> ToastManager:
        return self._toast

    def _navigate(self, page_id: str):
        if page_id not in self._pages:
            return
        widget = self._pages[page_id]
        self._stack.setCurrentWidget(widget)
        self._nav.set_active(page_id)

        # Refresh pages on navigation
        if page_id == "dashboard":
            self._refresh_dashboard()
        elif page_id == "projects":
            self._refresh_projects()
        elif page_id == "export" and self._current_project_id:
            self._load_export_page(self._current_project_id)
        elif page_id == "export_history":
            self._export_history_page.refresh()
        elif page_id == "transcript" and self._current_project_id:
            self._load_transcript_page(self._current_project_id)
        elif page_id == "story" and self._current_project_id:
            self._load_story_page(self._current_project_id)

    def _refresh_dashboard(self):
        session = get_session()
        try:
            pr = ProjectRepository(session)
            cr = ClipRepository(session)
            projects = pr.list_all()
            stats = {
                "projects": pr.count(),
                "videos": pr.count(),
                "clips": cr.count(),
                "exports": 0,
            }
            self._dashboard.refresh(projects, stats)
        finally:
            session.close()

    def _refresh_projects(self):
        session = get_session()
        try:
            projects = ProjectRepository(session).list_all()
            self._projects_page.refresh(projects)
        finally:
            session.close()

    def _on_project_created(self, project_id: int):
        self._current_project_id = project_id
        session = get_session()
        try:
            project = ProjectRepository(session).get(project_id)
            self._analysis_page.load_project(project)
        finally:
            session.close()
        self._navigate("analysis")
        self._toast.info(f"Project created — starting analysis")

    def _open_project(self, project_id: int):
        if not project_id:
            self._refresh_projects()
            self._navigate("projects")
            return

        self._current_project_id = project_id
        session = get_session()
        try:
            project = ProjectRepository(session).get(project_id)
            clips = ClipRepository(session).get_for_project(project_id)

            if project.status in ("new", "transcribing", "analyzing"):
                self._analysis_page.load_project(project)
                self._navigate("analysis")
            else:
                self._clip_library.load_project(project, clips)
                self._navigate("clips")
        finally:
            session.close()

    def _on_analysis_complete(self, project_id: int):
        session = get_session()
        try:
            project = ProjectRepository(session).get(project_id)
            clips = ClipRepository(session).get_for_project(project_id)
            self._clip_library.load_project(project, clips)
        finally:
            session.close()
        self._navigate("clips")
        self._toast.success(f"Analysis complete — {len(clips) if clips else 0} clips identified")

    def _on_export_requested(self, project_id: int):
        self._load_export_page(project_id)
        self._navigate("export")

    def _maybe_show_wizard(self):
        from ui.setup_wizard import SetupWizard, should_show_wizard
        if should_show_wizard():
            wizard = SetupWizard(self)
            wizard.exec()

    def _load_export_page(self, project_id: int):
        session = get_session()
        try:
            project = ProjectRepository(session).get(project_id)
            clips = ClipRepository(session).get_for_project(project_id)
            self._export_page.load_project(project, clips)
        finally:
            session.close()

    def _load_transcript_page(self, project_id: int):
        session = get_session()
        try:
            from database.repository import TranscriptRepository
            project = ProjectRepository(session).get(project_id)
            transcript = TranscriptRepository(session).get(project_id)
            self._transcript_page.load_project(project, transcript)
        finally:
            session.close()

    def _load_story_page(self, project_id: int):
        session = get_session()
        try:
            from database.repository import StorySummaryRepository
            project = ProjectRepository(session).get(project_id)
            # Try to get story summary
            try:
                from database.models import StorySummary
                summary = session.query(StorySummary).filter_by(project_id=project_id).first()
            except Exception:
                summary = None
            self._story_summary_page.load_summary(project, summary)
        finally:
            session.close()

    def _setup_shortcuts(self):
        shortcuts = [
            (QKeySequence("Ctrl+N"),      lambda: self._navigate("new_project")),
            (QKeySequence("Ctrl+O"),      lambda: self._navigate("projects")),
            (QKeySequence("Ctrl+D"),      lambda: self._navigate("dashboard")),
            (QKeySequence("Ctrl+L"),      lambda: self._navigate("clips")),
            (QKeySequence("Ctrl+T"),      lambda: self._navigate("transcript")),
            (QKeySequence("Ctrl+E"),      lambda: self._navigate("export_history")),
            (QKeySequence("Ctrl+,"),      lambda: self._navigate("app_settings")),
            (QKeySequence("Ctrl+Shift+,"),lambda: self._navigate("ai_settings")),
            (QKeySequence("F5"),          self._refresh_current),
        ]
        for seq, slot in shortcuts:
            sc = QShortcut(seq, self)
            sc.activated.connect(slot)

    def _setup_statusbar(self):
        bar = QStatusBar()
        bar.setStyleSheet(
            "QStatusBar { background:#16213E; color:#606080; font-size:11px; "
            "border-top:1px solid #0F3460; }"
        )
        self._status_msg = QLabel("")
        self._status_msg.setStyleSheet("color:#8080A0;")
        bar.addPermanentWidget(self._status_msg)
        self.setStatusBar(bar)
        self.statusBar().showMessage(f"StoryClip AI ready  |  Ctrl+N = New Project", 4000)

    def _refresh_current(self):
        current = None
        widget = self._stack.currentWidget()
        for pid, w in self._pages.items():
            if w is widget:
                current = pid
                break
        if current:
            self._navigate(current)

    def set_status(self, message: str, timeout_ms: int = 5000):
        self.statusBar().showMessage(message, timeout_ms)

