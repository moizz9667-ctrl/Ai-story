"""Anthropic Claude AI provider."""
import json
import re
from ai.provider_base import AIProviderBase
from ai.schemas import StoryContext, ClipCandidate
from ai.prompts import STORY_SUMMARY_PROMPT, CLIP_SELECTION_PROMPT
from utils.logging import get_logger

log = get_logger("anthropic_provider")

DEFAULT_MODEL = "claude-opus-4-5"


class AnthropicProvider(AIProviderBase):
    def __init__(self, api_key: str, model: str = DEFAULT_MODEL):
        self.api_key = api_key
        self.model = model
        self._client = None

    def _get_client(self):
        if self._client is None:
            import anthropic
            self._client = anthropic.Anthropic(api_key=self.api_key)
        return self._client

    def name(self) -> str:
        return f"Claude ({self.model})"

    def test_connection(self) -> tuple[bool, str]:
        try:
            client = self._get_client()
            msg = client.messages.create(
                model=self.model,
                max_tokens=16,
                messages=[{"role": "user", "content": "Say OK"}],
            )
            return True, f"Connected: {self.model}"
        except Exception as e:
            return False, str(e)

    def _call(self, prompt: str, max_tokens: int = 4096) -> str:
        client = self._get_client()
        msg = client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text

    def analyze_story_chunk(self, transcript_chunk: str) -> StoryContext:
        prompt = STORY_SUMMARY_PROMPT.format(transcript_chunk=transcript_chunk)
        response = self._call(prompt, max_tokens=2048)
        try:
            data = _extract_json(response)
            return StoryContext(**data)
        except Exception as e:
            log.warning("Story chunk parse error: %s", e)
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
        response = self._call(prompt, max_tokens=8192)
        return _parse_candidates(response, duration)


def _extract_json(text: str):
    """Extract JSON from possibly-wrapped response."""
    text = text.strip()
    # Strip markdown code blocks
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def _parse_candidates(response: str, duration: float) -> list[ClipCandidate]:
    try:
        data = _extract_json(response)
        if not isinstance(data, list):
            data = data.get("candidates", data.get("clips", []))
        candidates = []
        for item in data:
            try:
                c = ClipCandidate(**item)
                # Validate timestamps
                if c.start_time < 0 or c.end_time > duration + 5:
                    log.warning("Skipping clip with invalid timestamps: %s-%s (dur=%s)",
                                c.start_time, c.end_time, duration)
                    continue
                c.end_time = min(c.end_time, duration)
                candidates.append(c)
            except Exception as e:
                log.warning("Invalid candidate: %s", e)
        return candidates
    except Exception as e:
        log.error("Failed to parse candidates: %s\nResponse: %s", e, response[:500])
        return []
