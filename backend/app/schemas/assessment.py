"""Skill assessment schemas."""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class QuestionOut(BaseModel):
    id: str
    category: str
    difficulty: str
    prompt: str
    options: List[str]
    tags: List[str] = Field(default_factory=list)


class AssessmentSubmissionRequest(BaseModel):
    category: str = Field(..., min_length=1, max_length=80)
    difficulty: Optional[str] = Field(default="mixed")
    answers: Dict[str, int] = Field(..., description="Mapping of question_id -> selected option index (0-3)")
    time_taken_seconds: int = Field(default=0, ge=0, le=7200)


class QuestionReviewItem(BaseModel):
    question_id: str
    prompt: str
    difficulty: str
    selected_option: Optional[int]
    correct_option: int
    is_correct: bool
    explanation: str


class DifficultyBreakdown(BaseModel):
    total: int
    correct: int
    percentage: float


class AssessmentResultOut(BaseModel):
    id: str
    user_id: str
    category: str
    difficulty: str
    total_questions: int
    correct_answers: int
    score_percentage: float
    time_taken_seconds: int
    difficulty_breakdown: Dict[str, DifficultyBreakdown]
    question_reviews: List[QuestionReviewItem] = Field(default_factory=list)
    created_at: str
