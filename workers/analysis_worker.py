"""Background worker for AI story analysis and clip selection."""
from PySide6.QtCore import QThread, Signal
from ai.schemas import StoryContext, ClipCandidate
from core.story_analyzer import analyze_story
from core.clip_selector import select_clips
from utils.logging import get_logger

log = get_logger("analysis_worker")


class AnalysisWorker(QThread):
    progress = Signal(int, str)
    story_ready = Signal(object)       # StoryContext
    clips_ready = Signal(list)         # list[ClipCandidate]
    error = Signal(str)

    def __init__(self, provider, transcript_text: str, segments: list,
                 video_duration: float, settings: dict):
        super().__init__()
        self.provider = provider
        self.transcript_text = transcript_text
        self.segments = segments
        self.video_duration = video_duration
        self.settings = settings
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            self.progress.emit(5, "Analyzing story structure…")
            story_ctx = analyze_story(
                self.transcript_text,
                self.provider,
                progress_cb=lambda p, m: self.progress.emit(p // 2, m),
            )

            if self._cancelled:
                return

            self.story_ready.emit(story_ctx)
            self.progress.emit(55, "Selecting suspenseful moments…")

            clips = select_clips(
                segments=self.segments,
                story_context=story_ctx,
                video_duration=self.video_duration,
                provider=self.provider,
                num_clips=self.settings.get("num_clips", 10),
                min_duration=self.settings.get("min_duration", 30),
                max_duration=self.settings.get("max_duration", 60),
                selection_style=self.settings.get("selection_style", "All interesting moments"),
                min_score=self.settings.get("min_score", 50),
                progress_cb=lambda p, m: self.progress.emit(55 + p // 2, m),
            )

            if not self._cancelled:
                self.clips_ready.emit(clips)
                self.progress.emit(100, f"Found {len(clips)} clips")
        except Exception as e:
            log.exception("Analysis error")
            self.error.emit(str(e))
