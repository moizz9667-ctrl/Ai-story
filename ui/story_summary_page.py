"""Story summary panel — display AI-discovered narrative elements."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QSizePolicy, QGridLayout
)
from PySide6.QtCore import Qt

from ui.components.widgets import SectionHeader, Divider, make_label
from utils.logging import get_logger

log = get_logger("story_summary")


class StorySummaryPage(QWidget):
    def __init__(self):
        super().__init__()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader("Story Summary", "AI analysis of narrative structure"))
        layout.addWidget(Divider())

        self._info_label = make_label("No summary available. Run analysis first.")
        self._info_label.setStyleSheet("color: #8080A0; font-size: 13px;")
        layout.addWidget(self._info_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        self._content = QWidget()
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setSpacing(16)
        self._content_layout.addStretch()
        scroll.setWidget(self._content)
        layout.addWidget(scroll, 1)

    def load_summary(self, project, summary):
        self._clear_content()

        if not summary:
            self._info_label.show()
            return

        self._info_label.hide()

        project_name = make_label(f"Project: {project.name}", bold=True)
        project_name.setStyleSheet("font-size:14px; font-weight:bold; color:#E8E8F0;")
        self._content_layout.insertWidget(0, project_name)

        # Characters grid
        if summary.main_characters:
            chars = summary.main_characters
            if isinstance(chars, str):
                import json
                try:
                    chars = json.loads(chars)
                except Exception:
                    chars = [{"name": c.strip()} for c in chars.split(",")]
            self._add_section("Characters", self._build_characters(chars), index=1)

        sections = [
            ("Main Conflict", summary.main_conflict),
            ("Key Secrets", summary.secrets),
            ("Story Progression", summary.progression),
            ("Final Revelation", summary.final_revelation),
        ]
        idx = 2
        for title, text in sections:
            if text:
                self._add_section(title, self._build_text_card(text), index=idx)
                idx += 1

        # Turning points
        if summary.turning_points:
            tps = summary.turning_points
            if isinstance(tps, str):
                import json
                try:
                    tps = json.loads(tps)
                except Exception:
                    tps = [tps]
            self._add_section("Turning Points", self._build_turning_points(tps), index=idx)
            idx += 1

    def _clear_content(self):
        while self._content_layout.count() > 1:
            item = self._content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _add_section(self, title: str, widget: QWidget, index: int):
        header = make_label(title, bold=True)
        header.setStyleSheet(
            "font-size:14px; font-weight:bold; color:#7B2FBE; "
            "padding-bottom:4px; border-bottom:1px solid #3A3A5C;"
        )
        self._content_layout.insertWidget(index * 2 - 1, header)
        self._content_layout.insertWidget(index * 2, widget)

    def _build_characters(self, chars: list) -> QWidget:
        frame = QFrame()
        frame.setObjectName("card")
        grid = QGridLayout(frame)
        grid.setSpacing(10)

        for i, char in enumerate(chars):
            if isinstance(char, dict):
                name = char.get("name", "Unknown")
                role = char.get("role", "")
                traits = char.get("traits", "")
            else:
                name = str(char)
                role = ""
                traits = ""

            col = i % 3
            row = i // 3
            cell = QFrame()
            cell.setStyleSheet(
                "background:#252540; border-radius:8px; padding:8px;"
            )
            cell_layout = QVBoxLayout(cell)
            cell_layout.setSpacing(2)

            name_lbl = make_label(name, bold=True)
            name_lbl.setStyleSheet("font-size:13px; font-weight:bold; color:#E8E8F0;")
            cell_layout.addWidget(name_lbl)

            if role:
                role_lbl = make_label(role)
                role_lbl.setStyleSheet("font-size:11px; color:#7B2FBE;")
                cell_layout.addWidget(role_lbl)

            if traits:
                t_lbl = make_label(traits if isinstance(traits, str) else ", ".join(traits))
                t_lbl.setStyleSheet("font-size:11px; color:#8080A0;")
                t_lbl.setWordWrap(True)
                cell_layout.addWidget(t_lbl)

            grid.addWidget(cell, row, col)

        return frame

    def _build_text_card(self, text: str) -> QWidget:
        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        lbl = QLabel(text)
        lbl.setWordWrap(True)
        lbl.setStyleSheet("color:#C0C0D8; font-size:13px; line-height:1.6;")
        layout.addWidget(lbl)
        return frame

    def _build_turning_points(self, points: list) -> QWidget:
        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        layout.setSpacing(8)

        for i, point in enumerate(points):
            if isinstance(point, dict):
                desc = point.get("description", str(point))
                time = point.get("timestamp", "")
                significance = point.get("significance", "")
            else:
                desc = str(point)
                time = ""
                significance = ""

            row = QHBoxLayout()
            num = make_label(f"{i + 1}", bold=True)
            num.setStyleSheet(
                "font-size:14px; font-weight:bold; color:#7B2FBE; "
                "background:#2A1A4A; border-radius:12px; "
                "min-width:24px; max-width:24px; min-height:24px; max-height:24px;"
                "padding:2px; text-align:center;"
            )
            num.setAlignment(Qt.AlignCenter)
            row.addWidget(num)

            text_col = QVBoxLayout()
            desc_lbl = make_label(desc)
            desc_lbl.setWordWrap(True)
            desc_lbl.setStyleSheet("color:#E8E8F0; font-size:13px;")
            text_col.addWidget(desc_lbl)

            if time or significance:
                meta = []
                if time:
                    meta.append(f"⏱ {time}")
                if significance:
                    meta.append(significance)
                meta_lbl = make_label(" · ".join(meta))
                meta_lbl.setStyleSheet("color:#8080A0; font-size:11px;")
                text_col.addWidget(meta_lbl)

            row.addLayout(text_col, 1)
            layout.addLayout(row)

            if i < len(points) - 1:
                sep = QFrame()
                sep.setFrameShape(QFrame.HLine)
                sep.setStyleSheet("color:#2A2A4A;")
                layout.addWidget(sep)

        return frame
