"""Rank and de-duplicate clip candidates."""
from ai.schemas import ClipCandidate
from utils.logging import get_logger

log = get_logger("suspense_ranker")

WEIGHTS = {
    "suspense": 0.25,
    "emotional": 0.15,
    "shock": 0.20,
    "curiosity": 0.15,
    "context": 0.10,
    "tiktok": 0.15,
}


def score_candidate(c: ClipCandidate) -> float:
    return (
        c.suspense_score * WEIGHTS["suspense"] +
        c.emotional_score * WEIGHTS["emotional"] +
        c.shock_score * WEIGHTS["shock"] +
        c.curiosity_score * WEIGHTS["curiosity"] +
        c.context_score * WEIGHTS["context"] +
        c.tiktok_score * WEIGHTS["tiktok"]
    )


def rank_and_deduplicate(
    candidates: list[ClipCandidate],
    video_duration: float,
    min_score: float = 0,
    overlap_threshold: float = 30.0,
) -> list[ClipCandidate]:
    """Return ranked, de-duplicated candidates."""
    # Score and filter
    scored = [(score_candidate(c), c) for c in candidates]
    scored.sort(key=lambda x: x[0], reverse=True)
    scored = [(s, c) for s, c in scored if s >= min_score]

    # Validate timestamps
    valid = []
    for score, c in scored:
        if c.start_time < 0:
            continue
        if c.end_time > video_duration:
            c.end_time = video_duration
        if c.end_time <= c.start_time:
            continue
        valid.append((score, c))

    # De-duplicate overlapping clips
    selected: list[ClipCandidate] = []
    for score, c in valid:
        if not _overlaps_any(c, selected, overlap_threshold):
            selected.append(c)

    log.info("Ranked %d candidates → %d after dedup", len(candidates), len(selected))
    return selected


def _overlaps_any(candidate: ClipCandidate, selected: list[ClipCandidate], threshold: float) -> bool:
    for s in selected:
        overlap_start = max(candidate.start_time, s.start_time)
        overlap_end = min(candidate.end_time, s.end_time)
        if overlap_end - overlap_start > threshold:
            return True
    return False
