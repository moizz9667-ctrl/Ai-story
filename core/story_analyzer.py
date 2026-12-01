"""Analyze transcript to understand story structure."""
from typing import Callable
from ai.provider_base import AIProviderBase
from ai.schemas import StoryContext
from utils.config import MAX_TRANSCRIPT_CHUNK, CHUNK_OVERLAP
from utils.logging import get_logger

log = get_logger("story_analyzer")


def build_timestamped_transcript(segments: list[dict]) -> str:
    """Format segments as [MM:SS] text lines."""
    lines = []
    for seg in segments:
        start = seg["start"]
        m = int(start // 60)
        s = int(start % 60)
        lines.append(f"[{m:02d}:{s:02d}] {seg['text'].strip()}")
    return "\n".join(lines)


def analyze_story(
    transcript: str,
    provider: AIProviderBase,
    progress_cb: Callable[[int, str], None] = None,
) -> StoryContext:
    """Analyze full transcript in chunks, merging story context."""
    chunks = _split_transcript(transcript, MAX_TRANSCRIPT_CHUNK, CHUNK_OVERLAP)
    log.info("Analyzing story in %d chunks", len(chunks))

    merged = StoryContext()
    for i, chunk in enumerate(chunks):
        pct = int(10 + (i / len(chunks)) * 80)
        if progress_cb:
            progress_cb(pct, f"Analyzing story chunk {i+1}/{len(chunks)}…")
        ctx = provider.analyze_story_chunk(chunk)
        merged = _merge_contexts(merged, ctx)

    if progress_cb:
        progress_cb(95, "Story analysis complete")
    log.info("Story analysis done. Characters: %s", merged.main_characters[:3])
    return merged


def _split_transcript(text: str, chunk_size: int, overlap: int) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
        if start >= len(text):
            break
    return chunks


def _merge_contexts(base: StoryContext, new: StoryContext) -> StoryContext:
    chars = list(set(base.main_characters + new.main_characters))[:10]
    turning = list(set(base.turning_points + new.turning_points))[:10]
    return StoryContext(
        main_characters=chars,
        relationships=_combine(base.relationships, new.relationships),
        main_conflict=new.main_conflict or base.main_conflict,
        secrets=_combine(base.secrets, new.secrets),
        progression=_combine(base.progression, new.progression),
        turning_points=turning,
        final_revelation=new.final_revelation or base.final_revelation,
        raw_summary=_combine(base.raw_summary, new.raw_summary, sep="\n\n"),
    )


def _combine(a: str, b: str, sep: str = " ") -> str:
    if not a:
        return b
    if not b:
        return a
    return f"{a}{sep}{b}"
