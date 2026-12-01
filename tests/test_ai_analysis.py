"""Tests for AI analysis schemas and ranking."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from ai.schemas import ClipCandidate, StoryContext, AnalysisResult
from core.suspense_ranker import rank_and_deduplicate, score_candidate


def _make_candidate(clip_id="c1", start=0.0, end=30.0, **scores) -> ClipCandidate:
    defaults = dict(
        suspense_score=70, emotional_score=60, shock_score=65,
        curiosity_score=55, context_score=80, tiktok_score=75,
    )
    defaults.update(scores)
    return ClipCandidate(
        clip_id=clip_id,
        start_time=start,
        end_time=end,
        title="Test Clip",
        hook="Shocking hook",
        story_context="Important context",
        selection_reason="High suspense",
        transcript_excerpt="Dialogue here",
        **defaults,
    )


def test_score_calculation():
    c = _make_candidate()
    score = score_candidate(c)
    assert 0 <= score <= 100
    print(f"✓ Score calculation: {score:.1f}")


def test_overall_score_property():
    c = _make_candidate(suspense_score=100, emotional_score=100, shock_score=100,
                        curiosity_score=100, context_score=100, tiktok_score=100)
    assert c.overall_score == 100.0
    print("✓ Overall score property")


def test_deduplication():
    candidates = [
        _make_candidate("c1", 0.0, 30.0, suspense_score=90),
        _make_candidate("c2", 10.0, 40.0, suspense_score=80),  # overlaps c1
        _make_candidate("c3", 100.0, 130.0, suspense_score=85),  # no overlap
    ]
    ranked = rank_and_deduplicate(candidates, video_duration=300.0, overlap_threshold=20.0)
    # c1 and c2 overlap by 20s exactly - should deduplicate
    ids = [c.clip_id for c in ranked]
    assert "c1" in ids  # higher score wins
    assert "c3" in ids  # no overlap
    print(f"✓ Deduplication: {ids}")


def test_timestamp_validation():
    c = _make_candidate("c1", 0.0, 400.0)  # end > duration
    ranked = rank_and_deduplicate([c], video_duration=300.0)
    assert len(ranked) == 1
    assert ranked[0].end_time == 300.0  # clamped
    print("✓ Timestamp clamping")


def test_min_score_filter():
    candidates = [
        _make_candidate("high", 0.0, 30.0, suspense_score=90, emotional_score=90,
                        shock_score=90, curiosity_score=90, context_score=90, tiktok_score=90),
        _make_candidate("low", 60.0, 90.0, suspense_score=10, emotional_score=10,
                        shock_score=10, curiosity_score=10, context_score=10, tiktok_score=10),
    ]
    ranked = rank_and_deduplicate(candidates, video_duration=300.0, min_score=50)
    ids = [c.clip_id for c in ranked]
    assert "high" in ids
    assert "low" not in ids
    print(f"✓ Min score filter: {ids}")


def test_story_context_schema():
    ctx = StoryContext(
        main_characters=["Alice", "Bob"],
        main_conflict="Betrayal",
        final_revelation="Bob is the killer",
    )
    assert len(ctx.main_characters) == 2
    d = ctx.model_dump()
    assert d["main_conflict"] == "Betrayal"
    print("✓ StoryContext schema")


if __name__ == "__main__":
    test_score_calculation()
    test_overall_score_property()
    test_deduplication()
    test_timestamp_validation()
    test_min_score_filter()
    test_story_context_schema()
    print("\nAll AI analysis tests passed!")
