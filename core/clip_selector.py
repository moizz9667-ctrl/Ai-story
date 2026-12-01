"""Select final clips using AI analysis and suspense ranking."""
from typing import Callable
from ai.provider_base import AIProviderBase
from ai.schemas import StoryContext, ClipCandidate
from core.story_analyzer import build_timestamped_transcript
from core.suspense_ranker import rank_and_deduplicate
from utils.config import DEFAULT_PADDING_SECONDS
from utils.logging import get_logger

log = get_logger("clip_selector")


def select_clips(
    segments: list[dict],
    story_context: StoryContext,
    video_duration: float,
    provider: AIProviderBase,
    num_clips: int = 10,
    min_duration: int = 30,
    max_duration: int = 60,
    selection_style: str = "All interesting moments",
    min_score: int = 50,
    padding: float = DEFAULT_PADDING_SECONDS,
    progress_cb: Callable[[int, str], None] = None,
) -> list[ClipCandidate]:
    if progress_cb:
        progress_cb(5, "Preparing transcript for clip analysis…")

    transcript_str = build_timestamped_transcript(segments)

    if progress_cb:
        progress_cb(20, f"Asking AI to identify {num_clips} suspenseful moments…")

    raw_candidates = provider.select_clips(
        story_context=story_context,
        transcript_with_timestamps=transcript_str,
        duration=video_duration,
        num_clips=num_clips * 2,  # Request extra for de-dup
        min_duration=min_duration,
        max_duration=max_duration,
        selection_style=selection_style,
        min_score=min_score,
    )

    if progress_cb:
        progress_cb(70, f"Ranking {len(raw_candidates)} candidates…")

    ranked = rank_and_deduplicate(
        raw_candidates,
        video_duration,
        min_score=min_score,
    )

    # Apply padding
    final = []
    for c in ranked[:num_clips]:
        c.start_time = max(0.0, c.start_time - padding)
        c.end_time = min(video_duration, c.end_time + padding)
        final.append(c)

    if progress_cb:
        progress_cb(100, f"Selected {len(final)} clips")

    log.info("Final clip selection: %d clips", len(final))
    return final
