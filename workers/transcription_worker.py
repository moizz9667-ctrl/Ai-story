"""Background worker for transcription."""
from pathlib import Path
from PySide6.QtCore import QThread, Signal
from core.audio_extraction import extract_audio_for_transcription
from core.transcription import transcribe_audio, TranscriptionResult
from utils.logging import get_logger

log = get_logger("transcription_worker")


class TranscriptionWorker(QThread):
    progress = Signal(int, str)
    finished = Signal(object)   # TranscriptionResult
    error = Signal(str)

    def __init__(self, video_path: Path, project_id: int, model_size: str = "base"):
        super().__init__()
        self.video_path = video_path
        self.project_id = project_id
        self.model_size = model_size
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            self.progress.emit(5, "Extracting audio…")
            audio_path = extract_audio_for_transcription(self.video_path, self.project_id)

            if self._cancelled:
                return

            def on_progress(pct, msg):
                if not self._cancelled:
                    self.progress.emit(pct, msg)

            result = transcribe_audio(audio_path, self.model_size, on_progress)
            if not self._cancelled:
                self.finished.emit(result)
        except Exception as e:
            log.exception("Transcription error")
            self.error.emit(str(e))
