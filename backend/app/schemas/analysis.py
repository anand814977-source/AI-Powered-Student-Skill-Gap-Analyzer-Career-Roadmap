"""Skill gap, career recommendation, roadmap, and admin schemas."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class SkillGapAnalyzeRequest(BaseModel):
    career_id: Optional[str] = None
    career_title: Optional[str] = None
    include_ai_explanation: bool = True


class SkillComparisonItem(BaseModel):
    skill: str
    current_level: float
    required_level: float
    gap: float
    normalized_gap_percent: float
    status: Literal["strong", "moderate", "weak", "missing"]
    source: str


class SkillGapReportOut(BaseModel):
    id: str
    user_id: str
    career_id: str
    career_title: str
    overall_skill_score: float
    overall_gap_percentage: float
    readiness_percentage: float
    strong_skills: List[str]
    weak_skills: List[str]
    missing_skills: List[str]
    comparisons: List[SkillComparisonItem]
    ai_explanation: Optional[Dict[str, Any]] = None
    ai_status: str = "NOT_REQUESTED"
    rag_sources: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: str


class CareerRecommendRequest(BaseModel):
    include_ai_explanation: bool = True


class CareerMatchOut(BaseModel):
    career_id: str
    slug: str
    title: str
    description: str
    required_skills: Dict[str, int]
    compatibility_percentage: float
    skill_match_score: float
    interest_match_score: float
    education_match_score: float
    strong_matching_skills: List[str]
    missing_skills: List[str]
    improvement_suggestions: List[str]
    recommended_courses: List[str]
    career_opportunities: List[str]
    ai_explanation: Optional[str] = None


class SelectCareerGoalRequest(BaseModel):
    career_id: str


class RoadmapGenerateRequest(BaseModel):
    career_id: Optional[str] = None
    career_title: Optional[str] = None
    weekly_hours: int = Field(default=12, ge=2, le=60)
    target_weeks: int = Field(default=12, ge=4, le=52)
    confirm_overwrite: bool = False


class RoadmapTask(BaseModel):
    task_id: str
    title: str
    description: str
    level: Literal["beginner", "intermediate", "advanced"]
    week_number: int = Field(ge=1)
    estimated_hours: int = Field(default=4, ge=1)
    resources: List[str] = Field(default_factory=list)
    status: Literal["pending", "in_progress", "completed"] = "pending"


class RoadmapMilestone(BaseModel):
    month: int = Field(ge=1)
    title: str
    deliverable: str


class RoadmapLevelSection(BaseModel):
    level: Literal["beginner", "intermediate", "advanced"]
    summary: str
    focus_topics: List[str]
    tools: List[str]
    mini_projects: List[str]


class RoadmapProgressUpdateRequest(BaseModel):
    roadmap_id: str
    task_id: str
    status: Literal["pending", "in_progress", "completed"]


class CareerCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=100)
    slug: str = Field(..., min_length=2, max_length=100)
    description: str = Field(..., min_length=10, max_length=1000)
    required_skills: Dict[str, int]
    recommended_courses: List[str] = Field(default_factory=list)
    career_opportunities: List[str] = Field(default_factory=list)
    relevant_branches: List[str] = Field(default_factory=list)
    salary_range: str = ""


class CareerUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, min_length=10, max_length=1000)
    required_skills: Optional[Dict[str, int]] = None
    recommended_courses: Optional[List[str]] = None
    career_opportunities: Optional[List[str]] = None
    relevant_branches: Optional[List[str]] = None
    salary_range: Optional[str] = None


class SkillManageRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    category: str = Field(..., min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)


class ResourceManageRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    category: str = Field(..., min_length=1, max_length=80)
    provider: str = Field(default="Self-Paced", max_length=100)
    level: Literal["beginner", "intermediate", "advanced"] = "beginner"
    url: str = Field(..., min_length=5, max_length=500)
    resource_type: str = Field(default="Course", max_length=50)
    description: str = Field(default="", max_length=600)
