"""
Create a sample project for demo/testing purposes.

This script generates a short synthetic test video with spoken story segments,
imports it as a project, inserts a mock transcript and story summary, and
creates a few mock clip candidates — all without requiring a real API key.

Usage:
    cd /path/to/storyclip_ai
    python scripts/create_sample_project.py
"""
import sys
import json
import subprocess
import tempfile
from pathlib import Path

# Allow imports from project root
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from database.database import init_db, get_session
from database.models import Project, Transcript, StorySummary, Clip
from utils.config import PROJECTS_DIR


SAMPLE_TRANSCRIPT_SEGMENTS = [
    {"start": 0.0,   "end": 8.0,   "text": "Emma had no idea that the letter in her mailbox would change everything."},
    {"start": 8.0,   "end": 18.0,  "text": "It was sealed with red wax, no return address. Her name was written in handwriting she hadn't seen in twenty years."},
    {"start": 18.0,  "end": 30.0,  "text": "She almost didn't open it. But something compelled her — a feeling she couldn't name."},
    {"start": 30.0,  "end": 42.0,  "text": "Inside was a single photograph. Her and Daniel, the night before he disappeared."},
    {"start": 42.0,  "end": 56.0,  "text": "On the back, three words: 'I never left.' Emma's hands began to shake."},
    {"start": 56.0,  "end": 72.0,  "text": "She called the number at the bottom. It rang twice. A voice she'd recognize anywhere answered."},
    {"start": 72.0,  "end": 88.0,  "text": "Daniel had been hiding. Not from her — from the people who'd faked his death."},
    {"start": 88.0,  "end": 102.0, "text": "And now they knew she'd gotten the letter. Emma had until midnight to decide."},
    {"start": 102.0, "end": 118.0, "text": "She could run, or she could fight. Twenty years of grief turned into something harder."},
    {"start": 118.0, "end": 135.0, "text": "She chose to fight. And that decision would unravel a conspiracy that went all the way to the top."},
    {"start": 135.0, "end": 148.0, "text": "The truth was worse than the lie. And the lie had already cost her everything."},
    {"start": 148.0, "end": 160.0, "text": "But Daniel was alive. And together, they were going to burn it all down."},
]

SAMPLE_STORY_SUMMARY = {
    "main_characters": [
        {"name": "Emma", "role": "Protagonist", "traits": "Resilient, grieving, determined"},
        {"name": "Daniel", "role": "Presumed-dead lover", "traits": "Secretive, protective, haunted"},
        {"name": "The Organization", "role": "Antagonist", "traits": "Powerful, ruthless, hidden"},
    ],
    "relationships": "Emma and Daniel were deeply in love before his supposed death 20 years ago. His reappearance forces Emma to confront buried grief and a dangerous truth.",
    "main_conflict": "Daniel faked his death to protect Emma from a shadowy organization. His return letter now puts both of them at risk. Emma must choose between safety and fighting back.",
    "secrets": "Daniel's death was staged by the organization he was investigating. They have resources inside the government. Emma's father may have been involved.",
    "progression": "Discovery of letter → recognition of handwriting → confrontation with Daniel → revelation of conspiracy → decision to fight back",
    "turning_points": [
        {"description": "Emma recognizes Daniel's handwriting on the envelope", "significance": "High shock value"},
        {"description": "The photograph with 'I never left' on the back", "significance": "Highest emotional impact"},
        {"description": "Daniel answers the phone call", "significance": "Shocking reveal"},
        {"description": "Emma decides to fight instead of run", "significance": "Character transformation"},
    ],
    "final_revelation": "Daniel has been gathering evidence for years. Together they have enough to expose the organization — but someone inside already knows they've made contact.",
    "raw_summary": "A 20-year mystery unravels when Emma receives a letter from her presumed-dead lover Daniel. The story escalates from grief to conspiracy thriller as Emma chooses to confront the shadowy organization responsible.",
}

SAMPLE_CLIPS = [
    {
        "clip_number": 1,
        "title": "The Letter Arrives",
        "start_time": 8.0,
        "end_time": 56.0,
        "hook": "She almost didn't open it...",
        "story_context": "Emma discovers a letter from someone she thought was dead for 20 years",
        "selection_reason": "Builds mystery and dread perfectly — the photograph reveal is a killer hook",
        "transcript_excerpt": "It was sealed with red wax... Inside was a single photograph.",
        "suspense_score": 88.0,
        "emotional_score": 72.0,
        "shock_score": 85.0,
        "curiosity_score": 92.0,
        "context_score": 70.0,
        "tiktok_score": 90.0,
        "overall_score": 86.4,
    },
    {
        "clip_number": 2,
        "title": "He Answers the Phone",
        "start_time": 56.0,
        "end_time": 102.0,
        "hook": "A voice she'd recognize anywhere...",
        "story_context": "Emma calls the number and Daniel answers — he's been alive the entire time",
        "selection_reason": "Massive shock reveal. Perfect TikTok cliffhanger with the midnight deadline",
        "transcript_excerpt": "It rang twice. A voice she'd recognize anywhere answered.",
        "suspense_score": 95.0,
        "emotional_score": 88.0,
        "shock_score": 97.0,
        "curiosity_score": 85.0,
        "context_score": 78.0,
        "tiktok_score": 95.0,
        "overall_score": 92.1,
    },
    {
        "clip_number": 3,
        "title": "She Chooses to Fight",
        "start_time": 102.0,
        "end_time": 160.0,
        "hook": "Twenty years of grief turned into something harder...",
        "story_context": "Emma's transformation from victim to fighter — sets up the full arc",
        "selection_reason": "Powerful character moment. 'Burn it all down' is an instant viral line",
        "transcript_excerpt": "She chose to fight. And that decision would unravel a conspiracy.",
        "suspense_score": 82.0,
        "emotional_score": 95.0,
        "shock_score": 75.0,
        "curiosity_score": 88.0,
        "context_score": 85.0,
        "tiktok_score": 92.0,
        "overall_score": 86.0,
    },
]


def _create_test_video(output_path: Path, duration: int = 165) -> bool:
    """Create a minimal black video with silent audio for testing."""
    try:
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"color=c=black:s=1920x1080:d={duration}",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "35",
            "-c:a", "aac", "-b:a", "64k",
            "-t", str(duration),
            str(output_path),
        ]
        result = subprocess.run(cmd, capture_output=True, timeout=60)
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def create_sample_project(name: str = "Sample Story: The Letter") -> int:
    """Create and populate a sample project. Returns the project id."""
    init_db()

    # Create the video file location
    project_video_dir = PROJECTS_DIR / "sample"
    project_video_dir.mkdir(parents=True, exist_ok=True)
    video_path = project_video_dir / "sample_story.mp4"

    print("Creating sample test video (silent, ~165 seconds)…")
    video_ok = _create_test_video(video_path)
    if not video_ok:
        print("  Warning: FFmpeg not available or failed. Using placeholder path.")
        # Create a placeholder file so the project can still be created
        video_path.write_bytes(b"")

    full_text = " ".join(s["text"] for s in SAMPLE_TRANSCRIPT_SEGMENTS)

    session = get_session()
    try:
        # Create project
        project = Project(
            name=name,
            video_path=str(video_path),
            duration=160.0,
            resolution="1920x1080",
            file_size=video_path.stat().st_size if video_path.exists() else 0,
            status="ready",
        )
        session.add(project)
        session.flush()
        pid = project.id

        # Transcript
        transcript = Transcript(
            project_id=pid,
            full_text=full_text,
            segments=SAMPLE_TRANSCRIPT_SEGMENTS,
            language="en",
        )
        session.add(transcript)

        # Story summary
        summary = StorySummary(
            project_id=pid,
            main_characters=SAMPLE_STORY_SUMMARY["main_characters"],
            relationships=SAMPLE_STORY_SUMMARY["relationships"],
            main_conflict=SAMPLE_STORY_SUMMARY["main_conflict"],
            secrets=SAMPLE_STORY_SUMMARY["secrets"],
            progression=SAMPLE_STORY_SUMMARY["progression"],
            turning_points=SAMPLE_STORY_SUMMARY["turning_points"],
            final_revelation=SAMPLE_STORY_SUMMARY["final_revelation"],
            raw_summary=SAMPLE_STORY_SUMMARY["raw_summary"],
        )
        session.add(summary)

        # Clips
        for clip_data in SAMPLE_CLIPS:
            clip = Clip(project_id=pid, **clip_data)
            session.add(clip)

        session.commit()
        print(f"\n✅ Sample project created!")
        print(f"   Project ID : {pid}")
        print(f"   Name       : {name}")
        print(f"   Video      : {video_path}")
        print(f"   Clips      : {len(SAMPLE_CLIPS)}")
        print(f"\nLaunch the app and open 'My Projects' to see it.")
        return pid

    except Exception as e:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Create a sample StoryClip AI project")
    parser.add_argument("--name", default="Sample Story: The Letter",
                        help="Project name")
    args = parser.parse_args()
    create_sample_project(args.name)
