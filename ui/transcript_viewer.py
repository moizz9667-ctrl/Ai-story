"""Transcript viewer page — full text with timestamps and search."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QLineEdit, QTextEdit, QSplitter,
    QListWidget, QListWidgetItem
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QTextCursor, QTextCharFormat, QColor, QFont

from ui.components.widgets import SectionHeader, Divider, make_label
from utils.logging import get_logger

log = get_logger("transcript_viewer")


class TranscriptViewerPage(QWidget):
    seek_requested = Signal(float)  # emitted when user clicks a segment timestamp

    def __init__(self):
        super().__init__()
        self._project = None
        self._segments = []
        self._search_timer = QTimer()
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self._do_search)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader("Transcript Viewer", "Full transcript with timestamps"))
        layout.addWidget(Divider())

        # Search bar
        search_row = QHBoxLayout()
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search transcript…")
        self._search_input.setStyleSheet(
            "background:#252540; border:1px solid #3A3A5C; border-radius:6px;"
            "padding:6px 12px; color:#E8E8F0; font-size:13px;"
        )
        self._search_input.textChanged.connect(lambda: self._search_timer.start(300))
        search_row.addWidget(self._search_input, 1)

        self._search_count = make_label("")
        self._search_count.setStyleSheet("color:#8080A0; font-size:12px; min-width:80px;")
        search_row.addWidget(self._search_count)

        btn_prev = QPushButton("▲ Prev")
        btn_prev.setObjectName("secondaryButton")
        btn_prev.setFixedWidth(70)
        btn_prev.clicked.connect(lambda: self._navigate_match(-1))
        btn_next = QPushButton("▼ Next")
        btn_next.setObjectName("secondaryButton")
        btn_next.setFixedWidth(70)
        btn_next.clicked.connect(lambda: self._navigate_match(1))

        search_row.addWidget(btn_prev)
        search_row.addWidget(btn_next)
        layout.addLayout(search_row)

        # Main splitter: segment list | full text
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(1)

        # Segment list (left)
        seg_frame = QFrame()
        seg_frame.setObjectName("card")
        seg_layout = QVBoxLayout(seg_frame)
        seg_layout.setContentsMargins(8, 8, 8, 8)
        seg_layout.addWidget(make_label("Segments", bold=True))
        self._seg_list = QListWidget()
        self._seg_list.setStyleSheet(
            "QListWidget { background:#1A1A2E; border:none; font-size:11px; }"
            "QListWidget::item { padding:4px 6px; border-bottom:1px solid #252540; }"
            "QListWidget::item:selected { background:#7B2FBE; }"
            "QListWidget::item:hover { background:#252540; }"
        )
        self._seg_list.itemClicked.connect(self._on_segment_clicked)
        seg_layout.addWidget(self._seg_list, 1)
        seg_frame.setMaximumWidth(220)
        splitter.addWidget(seg_frame)

        # Full transcript (right)
        text_frame = QFrame()
        text_frame.setObjectName("card")
        text_layout = QVBoxLayout(text_frame)
        text_layout.setContentsMargins(8, 8, 8, 8)

        hdr = QHBoxLayout()
        hdr.addWidget(make_label("Full Transcript", bold=True))
        hdr.addStretch()
        self._lang_label = make_label("")
        self._lang_label.setStyleSheet("color:#8080A0; font-size:11px;")
        hdr.addWidget(self._lang_label)
        text_layout.addLayout(hdr)

        self._text_view = QTextEdit()
        self._text_view.setReadOnly(True)
        self._text_view.setStyleSheet(
            "background:#1A1A2E; color:#E8E8F0; border:none;"
            "font-size:13px; font-family:'Segoe UI', sans-serif; line-height:1.6;"
            "selection-background-color:#7B2FBE;"
        )
        text_layout.addWidget(self._text_view, 1)
        splitter.addWidget(text_frame)

        splitter.setSizes([200, 800])
        layout.addWidget(splitter, 1)

        # Footer stats
        self._stats_label = make_label("")
        self._stats_label.setStyleSheet("color:#606080; font-size:11px;")
        layout.addWidget(self._stats_label)

        self._search_matches = []
        self._match_index = 0

    def load_project(self, project, transcript):
        self._project = project
        self._segments = []
        self._seg_list.clear()

        if not transcript:
            self._text_view.setPlainText("No transcript available. Run analysis first.")
            self._stats_label.setText("")
            return

        self._segments = transcript.segments or []
        language = getattr(transcript, "language", "en") or "en"
        self._lang_label.setText(f"Language: {language.upper()}")

        # Populate segment list
        for seg in self._segments:
            start = seg.get("start", 0)
            m, s = int(start // 60), int(start % 60)
            item = QListWidgetItem(f"[{m:02d}:{s:02d}]")
            item.setData(Qt.UserRole, start)
            item.setToolTip(seg.get("text", "")[:80])
            self._seg_list.addItem(item)

        # Build formatted transcript
        self._render_transcript(transcript.full_text, self._segments)

        word_count = len(transcript.full_text.split())
        self._stats_label.setText(
            f"{len(self._segments)} segments · ~{word_count:,} words · "
            f"{project.duration / 60:.1f} min video"
        )

    def _render_transcript(self, full_text: str, segments: list):
        """Render transcript with timestamp markers."""
        self._text_view.clear()
        cursor = self._text_view.textCursor()

        ts_fmt = QTextCharFormat()
        ts_fmt.setForeground(QColor("#7B2FBE"))
        ts_fmt.setFontWeight(QFont.Bold)
        ts_fmt.setFontPointSize(10)

        txt_fmt = QTextCharFormat()
        txt_fmt.setForeground(QColor("#E8E8F0"))
        txt_fmt.setFontPointSize(12)

        if segments:
            for seg in segments:
                start = seg.get("start", 0)
                m, s = int(start // 60), int(start % 60)
                cursor.insertText(f"[{m:02d}:{s:02d}]  ", ts_fmt)
                cursor.insertText(seg.get("text", "").strip() + "\n\n", txt_fmt)
        else:
            cursor.insertText(full_text, txt_fmt)

        self._text_view.setTextCursor(cursor)
        self._text_view.moveCursor(QTextCursor.Start)

    def _on_segment_clicked(self, item: QListWidgetItem):
        start_time = item.data(Qt.UserRole)
        if start_time is not None:
            self.seek_requested.emit(float(start_time))
            # Scroll text to match (find the timestamp marker)
            ts = f"[{int(start_time // 60):02d}:{int(start_time % 60):02d}]"
            doc = self._text_view.document()
            cursor = doc.find(ts)
            if not cursor.isNull():
                self._text_view.setTextCursor(cursor)
                self._text_view.ensureCursorVisible()

    def _do_search(self):
        query = self._search_input.text().strip()
        self._search_matches = []
        self._match_index = 0

        # Clear previous highlights
        cursor = QTextCursor(self._text_view.document())
        clear_fmt = QTextCharFormat()
        cursor.select(QTextCursor.Document)
        cursor.setCharFormat(clear_fmt)
        cursor.clearSelection()
        # Re-render to restore original colors
        if self._project and self._segments:
            from database.database import get_session
            from database.repository import TranscriptRepository
            session = get_session()
            try:
                tr = TranscriptRepository(session).get(self._project.id)
                if tr:
                    self._render_transcript(tr.full_text, self._segments)
            finally:
                session.close()

        if not query:
            self._search_count.setText("")
            return

        # Highlight all matches
        highlight_fmt = QTextCharFormat()
        highlight_fmt.setBackground(QColor("#7B2FBE"))
        highlight_fmt.setForeground(QColor("#FFFFFF"))

        doc = self._text_view.document()
        cursor = doc.find(query, 0, QTextCursor.FindFlags())
        while not cursor.isNull():
            self._search_matches.append(cursor.position())
            cursor.mergeCharFormat(highlight_fmt)
            cursor = doc.find(query, cursor, QTextCursor.FindFlags())

        count = len(self._search_matches)
        self._search_count.setText(f"{count} match{'es' if count != 1 else ''}")
        if count:
            self._navigate_match(1)

    def _navigate_match(self, direction: int):
        if not self._search_matches:
            return
        self._match_index = (self._match_index + direction) % len(self._search_matches)
        pos = self._search_matches[self._match_index]
        cursor = QTextCursor(self._text_view.document())
        cursor.setPosition(pos)
        self._text_view.setTextCursor(cursor)
        self._text_view.ensureCursorVisible()
        self._search_count.setText(
            f"{self._match_index + 1}/{len(self._search_matches)}"
        )
