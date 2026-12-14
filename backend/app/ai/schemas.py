"""Strict Pydantic schemas for validating structured JSON returned by Google Gemini."""

from typing import List, Literal
from pydantic import BaseModel, Field


class SkillGapAIExplanation(BaseModel):
    executive_summary: str = Field(..., min_length=10)
    priority_focus_areas: List[str] = Field(..., min_length=1)
    actionable_recommendations: List[str] = Field(..., min_length=1)
    study_strategy: str = Field(..., min_length=10)
    referenced_sources: List[str] = Field(default_factory=list)


class CareerAIExplanation(BaseModel):
    suitability_summary: str = Field(..., min_length=10)
    key_strengths_leveraged: List[str] = Field(..., min_length=1)
    growth_opportunities: List[str] = Field(..., min_length=1)
    next_steps: List[str] = Field(..., min_length=1)
    referenced_sources: List[str] = Field(default_factory=list)


class GeneratedRoadmapTask(BaseModel):
    title: str = Field(..., min_length=3)
    description: str = Field(..., min_length=5)
    level: Literal["beginner", "intermediate", "advanced"]
    week_number: int = Field(..., ge=1, le=52)
    estimated_hours: int = Field(default=4, ge=1, le=40)
    resources: List[str] = Field(default_factory=list)


class GeneratedLevelSection(BaseModel):
    level: Literal["beginner", "intermediate", "advanced"]
    summary: str = Field(..., min_length=10)
    focus_topics: List[str] = Field(..., min_length=1)
    tools: List[str] = Field(..., min_length=1)
    mini_projects: List[str] = Field(..., min_length=1)


class GeneratedMilestone(BaseModel):
    month: int = Field(..., ge=1, le=12)
    title: str = Field(..., min_length=3)
    deliverable: str = Field(..., min_length=5)


class GeneratedRoadmapPayload(BaseModel):
    career_title: str = Field(..., min_length=2)
    overview: str = Field(..., min_length=10)
    estimated_duration_weeks: int = Field(..., ge=4, le=52)
    levels: List[GeneratedLevelSection] = Field(..., min_length=3, max_length=3)
    weekly_goals: List[str] = Field(..., min_length=2)
    monthly_milestones: List[GeneratedMilestone] = Field(..., min_length=1)
    tasks: List[GeneratedRoadmapTask] = Field(..., min_length=3)
    project_suggestions: List[str] = Field(..., min_length=1)
    referenced_sources: List[str] = Field(default_factory=list)


class LearningSuggestionsPayload(BaseModel):
    top_priorities: List[str] = Field(..., min_length=1)
    weekly_habit_tips: List[str] = Field(..., min_length=1)
    recommended_projects: List[str] = Field(..., min_length=1)


class StudentPerformanceAnalysisPayload(BaseModel):
    overall_narrative: str = Field(..., min_length=10)
    strongest_domains: List[str] = Field(default_factory=list)
    improvement_domains: List[str] = Field(default_factory=list)
    recommended_next_assessments: List[str] = Field(default_factory=list)
