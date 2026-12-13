"""Pydantic schemas for every LLM feature (the 'typed result' half of the Reliable-LLM contract)."""
from __future__ import annotations

from pydantic import BaseModel, Field


class FeedbackSummaryOut(BaseModel):
    struggles: list[str] = Field(default_factory=list, max_length=6)
    appreciations: list[str] = Field(default_factory=list, max_length=6)
    suggestions: list[str] = Field(default_factory=list, max_length=5)
    one_line: str = ""


class RiskExplanationOut(BaseModel):
    summary: str
    actions: list[str] = Field(default_factory=list, max_length=5)


class ResumeSuggestionsOut(BaseModel):
    rewrites: list[dict] = Field(default_factory=list, max_length=8)  # {before, after, why}
    missing_keywords_tips: list[str] = Field(default_factory=list, max_length=8)
    summary: str = ""


class CareerNarrativeOut(BaseModel):
    narrative: str
    next_steps: list[str] = Field(default_factory=list, max_length=5)


class PlanItem(BaseModel):
    title: str
    focus: str = ""
    tasks: list[str] = Field(default_factory=list)
    resources: list[dict] = Field(default_factory=list)  # {title, url}


class QuizQ(BaseModel):
    question: str
    options: list[str]
    answer_index: int
    explanation: str = ""


class LearningPlanOut(BaseModel):
    title: str
    horizon: str
    summary: str
    items: list[PlanItem]
    quiz: list[QuizQ] = Field(default_factory=list)


class InterviewQuestionsOut(BaseModel):
    questions: list[str] = Field(min_length=3, max_length=6)


class InterviewTurnOut(BaseModel):
    acknowledgement: str
    follow_up: str


class InterviewRubricOut(BaseModel):
    score: int = Field(ge=0, le=100)
    communication: int = Field(ge=0, le=10)
    technicalAccuracy: int = Field(ge=0, le=10)
    problemSolving: int = Field(ge=0, le=10)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    nextSteps: list[str] = Field(default_factory=list)


class MatchNoteOut(BaseModel):
    note: str


class AdmissionPlanOut(BaseModel):
    summary: str
    tips: list[str] = Field(default_factory=list, max_length=5)


class CopilotOut(BaseModel):
    reply: str
    action: dict | None = None  # {"type": ..., "args": {...}}


class StudyAnswerOut(BaseModel):
    answer: str
    cited: list[int] = Field(default_factory=list, max_length=8)
    followups: list[str] = Field(default_factory=list, max_length=3)


class ResumeQuestionsOut(BaseModel):
    questions: list[str] = Field(min_length=1, max_length=4)
