"""Tests for clip selection and story analysis helpers."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from core.story_analyzer import build_timestamped_transcript, _split_transcript, _merge_contexts
from ai.schemas import StoryContext


def test_build_timestamped_transcript():
    segs = [
        {"start": 0.0, "end": 2.0, "text": "Hello"},
        {"start": 65.0, "end": 68.0, "text": "World"},
    ]
    result = build_timestamped_transcript(segs)
    assert "[00:00] Hello" in result
    assert "[01:05] World" in result
    print("✓ Timestamped transcript")


def test_split_transcript():
    text = "A" * 10000
    chunks = _split_transcript(text, chunk_size=1000, overlap=100)
    assert len(chunks) > 1
    assert all(len(c) <= 1000 for c in chunks)
    # Check overlap
    for i in range(len(chunks) - 1):
        assert chunks[i][-100:] == chunks[i+1][:100]
    print(f"✓ Transcript splitting: {len(chunks)} chunks")


def test_merge_contexts():
    base = StoryContext(
        main_characters=["Alice"],
        main_conflict="Missing money",
        turning_points=["Alice finds letter"],
    )
    new = StoryContext(
        main_characters=["Bob", "Alice"],
        main_conflict="Betrayal revealed",
        turning_points=["Bob confesses"],
        final_revelation="Bob stole the money",
    )
    merged = _merge_contexts(base, new)
    assert "Alice" in merged.main_characters
    assert "Bob" in merged.main_characters
    assert merged.final_revelation == "Bob stole the money"
    assert len(merged.turning_points) == 2
    print(f"✓ Context merging: {merged.main_characters}")


def test_database_operations():
    from database.database import init_db, get_session
    from database.repository import ProjectRepository, ClipRepository
    import tempfile

    init_db()
    session = get_session()
    try:
        pr = ProjectRepository(session)
        p = pr.create("Test Project", "/tmp/test.mp4")
        assert p.id > 0
        assert p.name == "Test Project"

        pr.update_metadata(p.id, duration=120.5, resolution="1920x1080")
        p2 = pr.get(p.id)
        assert p2.duration == 120.5

        count = pr.count()
        assert count >= 1

        pr.delete(p.id)
        assert pr.get(p.id) is None
        print("✓ Database CRUD operations")
    finally:
        session.close()


if __name__ == "__main__":
    test_build_timestamped_transcript()
    test_split_transcript()
    test_merge_contexts()
    test_database_operations()
    print("\nAll clip selection tests passed!")
