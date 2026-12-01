"""Background worker for video rendering."""
from pathlib import Path
from PySide6.QtCore import QThread, Signal
from core.video_renderer import render_clip
from core.subtitle_generator import generate_subtitles_for_clip
from utils.logging import get_logger

log = get_logger("rendering_worker")


class RenderingWorker(QThread):
    clip_progress = Signal(int, int, str)   # clip_index, percent, message
    clip_done = Signal(int, str)             # clip_index, output_path
    clip_error = Signal(int, str)            # clip_index, error
    all_done = Signal()
    error = Signal(str)

    def __init__(self, render_tasks: list[dict]):
        """render_tasks: list of dicts with keys:
        index, source_video, start, end, output_path, subtitle_path,
        layout, all_segments, clip_start, clip_end, subtitle_style
        """
        super().__init__()
        self.render_tasks = render_tasks
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            for task in self.render_tasks:
                if self._cancelled:
                    break
                idx = task["index"]
                try:
                    self.clip_progress.emit(idx, 5, "Generating subtitles…")

                    # Generate subtitle SRT
                    sub_path = None
                    if task.get("all_segments") and task.get("subtitle_path"):
                        sub_path = generate_subtitles_for_clip(
                            task["all_segments"],
                            task["start"],
                            task["end"],
                            Path(task["subtitle_path"]),
                            task.get("subtitle_style", "modern"),
                        )

                    self.clip_progress.emit(idx, 20, "Rendering clip…")

                    out = render_clip(
                        source_video=Path(task["source_video"]),
                        clip_start=task["start"],
                        clip_end=task["end"],
                        output_path=Path(task["output_path"]),
                        layout=task.get("layout", "blur_bg"),
                        subtitle_path=sub_path,
                        progress_cb=lambda p, m: self.clip_progress.emit(idx, 20 + int(p * 0.8), m),
                    )

                    self.clip_done.emit(idx, str(out))
                except Exception as e:
                    log.exception("Render error for clip %d", idx)
                    self.clip_error.emit(idx, str(e))

            self.all_done.emit()
        except Exception as e:
            log.exception("Fatal rendering error")
            self.error.emit(str(e))
