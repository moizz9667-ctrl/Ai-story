"""Google Gemini AI provider."""
import json
import re
from ai.provider_base import AIProviderBase
from ai.schemas import StoryContext, ClipCandidate
from ai.prompts import STORY_SUMMARY_PROMPT, CLIP_SELECTION_PROMPT
from ai.anthropic_provider import _extract_json, _parse_candidates
from utils.logging import get_logger

log = get_logger("gemini_provider")

DEFAULT_MODEL = "gemini-1.5-pro"


class GeminiProvider(AIProviderBase):
    def __init__(self, api_key: str, model: str = DEFAULT_MODEL):
        self.api_key = api_key
        self.model = model
        self._client = None

    def _get_client(self):
        if self._client is None:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self._client = genai.GenerativeModel(self.model)
        return self._client

    def name(self) -> str:
        return f"Gemini ({self.model})"

    def test_connection(self) -> tuple[bool, str]:
        try:
            model = self._get_client()
            model.generate_content("Say OK")
            return True, f"Connected: {self.model}"
        except Exception as e:
            return False, str(e)

    def _call(self, prompt: str) -> str:
        model = self._get_client()
        response = model.generate_content(prompt)
        return response.text

    def analyze_story_chunk(self, transcript_chunk: str) -> StoryContext:
        prompt = STORY_SUMMARY_PROMPT.format(transcript_chunk=transcript_chunk)
        response = self._call(prompt)
        try:
            data = _extract_json(response)
            return StoryContext(**data)
        except Exception as e:
            log.warning("Gemini story chunk parse error: %s", e)
            return StoryContext(raw_summary=response[:1000])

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
        context_str = json.dumps(story_context.model_dump(), indent=2)
        prompt = CLIP_SELECTION_PROMPT.format(
            story_context=context_str,
            transcript_with_timestamps=transcript_with_timestamps,
            duration=duration,
            num_clips=num_clips,
            min_duration=min_duration,
            max_duration=max_duration,
            selection_style=selection_style,
            min_score=min_score,
        )
        response = self._call(prompt)
        return _parse_candidates(response, duration)
