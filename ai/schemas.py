"""Pydantic schemas for AI structured responses."""
from pydantic import BaseModel, Field, field_validator
from typing import Optional


class ClipCandidate(BaseModel):
    clip_id: str
    start_time: float
    end_time: float
    title: str
    hook: str
    story_context: str
    suspense_score: float = Field(ge=0, le=100)
    emotional_score: float = Field(ge=0, le=100)
    shock_score: float = Field(ge=0, le=100)
    curiosity_score: float = Field(ge=0, le=100)
    context_score: float = Field(ge=0, le=100)
    tiktok_score: float = Field(ge=0, le=100)
    selection_reason: str
    transcript_excerpt: str

    @property
    def overall_score(self) -> float:
        return (
            self.suspense_score * 0.25 +
            self.emotional_score * 0.15 +
            self.shock_score * 0.20 +
            self.curiosity_score * 0.15 +
            self.context_score * 0.10 +
            self.tiktok_score * 0.15
        )

    @field_validator("start_time", "end_time")
    @classmethod
    def non_negative(cls, v):
        if v < 0:
            raise ValueError("Timestamps must be non-negative")
        return v


class StoryContext(BaseModel):
    main_characters: list[str] = Field(default_factory=list)
    relationships: str = ""
    main_conflict: str = ""
    secrets: str = ""
    progression: str = ""
    turning_points: list[str] = Field(default_factory=list)
    final_revelation: str = ""
    raw_summary: str = ""


class AnalysisResult(BaseModel):
    story_context: StoryContext
    candidates: list[ClipCandidate]
