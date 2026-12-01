"""Base class for AI providers."""
from abc import ABC, abstractmethod
from ai.schemas import StoryContext, ClipCandidate


class AIProviderBase(ABC):
    @abstractmethod
    def test_connection(self) -> tuple[bool, str]:
        """Return (success, message)."""

    @abstractmethod
    def analyze_story_chunk(self, transcript_chunk: str) -> StoryContext:
        """Analyze a portion of transcript and return story context."""

    @abstractmethod
    def select_clips(
        self,
        story_context: StoryContext,
        transcript_with_timestamps: str,
        duration: float,
        num_clips: int,
        min_duration: int,
        max_duration: int,
        selection_style: str,
        min_score: int,
    ) -> list[ClipCandidate]:
        """Select clip candidates from transcript."""

    def name(self) -> str:
        return self.__class__.__name__
