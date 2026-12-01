"""AI prompts for story analysis."""

STORY_SUMMARY_PROMPT = """You are an expert story analyst specializing in AI-generated stories for social media.

Analyze the following transcript excerpt and extract structured story information.
Focus on identifying key narrative elements that make stories compelling.

TRANSCRIPT:
{transcript_chunk}

Extract and return a JSON object with these exact fields:
{{
  "main_characters": ["list of character names"],
  "relationships": "description of key character relationships",
  "main_conflict": "the central conflict driving the story",
  "secrets": "important secrets or hidden information revealed",
  "progression": "how the story progresses in this section",
  "turning_points": ["list of major turning points or revelations"],
  "final_revelation": "any final twist or revelation (empty string if none yet)",
  "raw_summary": "2-3 paragraph narrative summary of this section"
}}

Return ONLY the JSON object, no markdown, no explanation."""


CLIP_SELECTION_PROMPT = """You are an expert TikTok content curator specializing in AI story videos.

STORY CONTEXT:
{story_context}

FULL TRANSCRIPT WITH TIMESTAMPS:
{transcript_with_timestamps}

VIDEO DURATION: {duration} seconds

Your task: Identify the {num_clips} most suspenseful and engaging moments for TikTok clips.

SELECTION CRITERIA - Look for:
- Shocking revelations and plot twists
- Betrayal, revenge, justice moments
- Family conflicts and emotional confrontations
- Secrets being exposed
- Dramatic arguments and confrontations
- Cliffhangers that make viewers need to know more
- Unexpected character appearances
- Karma moments

AVOID:
- Ordinary introductions or scene-setting
- Repetitive dialogue
- Unimportant narration without payoff
- Scenes with no meaningful context

CLIP DURATION REQUIREMENT: Each clip should be {min_duration}-{max_duration} seconds.
Selection style: {selection_style}
Minimum score threshold: {min_score}

IMPORTANT RULES:
1. Include ENOUGH preceding context (10-15 seconds) so the moment is understandable
2. Each clip needs: strong opening hook + story development + suspenseful ending
3. Never invent timestamps - use only timestamps from the provided transcript
4. No two clips should cover the same scene
5. Timestamps must be within [0, {duration}] seconds

Return a JSON array of clip candidates:
[
  {{
    "clip_id": "clip_001",
    "start_time": <float seconds>,
    "end_time": <float seconds>,
    "title": "Compelling short title",
    "hook": "Opening line that hooks viewers",
    "story_context": "Why this moment matters in the story",
    "suspense_score": <0-100>,
    "emotional_score": <0-100>,
    "shock_score": <0-100>,
    "curiosity_score": <0-100>,
    "context_score": <0-100>,
    "tiktok_score": <0-100>,
    "selection_reason": "Why this is a great TikTok clip",
    "transcript_excerpt": "Key dialogue from this moment"
  }}
]

Return ONLY the JSON array, no markdown, no explanation."""
