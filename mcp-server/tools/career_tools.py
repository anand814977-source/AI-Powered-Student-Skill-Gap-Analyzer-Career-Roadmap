"""Validated tool implementations for the SkillGap AI MCP Server."""

import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.database.seed_data import SEED_CAREERS, SEED_RESOURCES


class StudentSkillsInput(BaseModel):
    student_email: str = Field(..., min_length=3)
    api_token: Optional[str] = None


class AnalyzeSkillGapInput(BaseModel):
    career_title: str = Field(..., min_length=2)
    current_skills: Dict[str, float] = Field(default_factory=dict)


class CareerRequirementsInput(BaseModel):
    career_title_or_slug: str = Field(..., min_length=2)


class RecommendCareersInput(BaseModel):
    current_skills: Dict[str, float] = Field(default_factory=dict)
    interests: List[str] = Field(default_factory=list)
    branch: str = Field(default="Computer Science")


class GenerateRoadmapInput(BaseModel):
    career_title: str = Field(..., min_length=2)
    missing_skills: List[str] = Field(default_factory=list)
    weak_skills: List[str] = Field(default_factory=list)
    weekly_hours: int = Field(default=12, ge=2, le=60)
    target_weeks: int = Field(default=12, ge=4, le=52)


class SearchResourcesInput(BaseModel):
    category: Optional[str] = None
    level: Optional[str] = None
    query: Optional[str] = None


def _check_mcp_token(provided_token: Optional[str]) -> Optional[str]:
    expected = (os.getenv("MCP_API_TOKEN") or "").strip()
    if expected and not expected.startswith("replace-") and provided_token != expected:
        return "Unauthorized: invalid MCP_API_TOKEN."
    return None


async def _get_mongo_db():
    settings = get_settings()
    if not settings.is_mongodb_configured:
        return None
    from motor.motor_asyncio import AsyncIOMotorClient

    client = AsyncIOMotorClient(settings.MONGODB_URI, serverSelectionTimeoutMS=3000)
    await client.admin.command("ping")
    return client[settings.DATABASE_NAME]


async def tool_get_student_skills(payload: StudentSkillsInput) -> Dict[str, Any]:
    auth_err = _check_mcp_token(payload.api_token)
    if auth_err:
        return {"status": "ERROR", "error": auth_err}

    db = None
    try:
        db = await _get_mongo_db()
    except Exception:
        db = None

    if db is None:
        return {
            "status": "NOT_CONFIGURED",
            "data_source": "mongodb_not_configured",
            "message": "MONGODB_URI is not configured; cannot look up live student account.",
            "student_email": payload.student_email,
        }

    user = await db["users"].find_one({"email": payload.student_email.strip().lower()})
    if not user:
        return {"status": "NOT_FOUND", "message": f"No user found for {payload.student_email}"}

    return {
        "status": "OK",
        "data_source": "mongodb_atlas",
        "student_name": user.get("full_name"),
        "branch": user.get("branch"),
        "academic_year": user.get("academic_year"),
        "technical_skills": user.get("technical_skills") or {},
        "verified_assessment_scores": user.get("verified_assessment_scores") or {},
        "career_interests": user.get("career_interests") or [],
    }


async def tool_get_career_requirements(payload: CareerRequirementsInput) -> Dict[str, Any]:
    needle = payload.career_title_or_slug.strip().lower()
    careers = SEED_CAREERS
    data_source = "seed_catalog"
    try:
        db = await _get_mongo_db()
        if db is not None:
            db_careers = await db["career_roles"].find({}, {"_id": 0}).to_list(length=100)
            if db_careers:
                careers = db_careers
                data_source = "mongodb_atlas"
    except Exception:
        pass

    for c in careers:
        if c["title"].lower() == needle or c["slug"].lower() == needle or needle in c["title"].lower():
            return {"status": "OK", "data_source": data_source, "career": c}
    return {"status": "NOT_FOUND", "message": f"Career '{payload.career_title_or_slug}' not found."}


async def tool_analyze_skill_gap(payload: AnalyzeSkillGapInput) -> Dict[str, Any]:
    career_res = await tool_get_career_requirements(
        CareerRequirementsInput(career_title_or_slug=payload.career_title)
    )
    if career_res.get("status") != "OK":
        return career_res

    career = career_res["career"]
    req_skills: Dict[str, int] = career.get("required_skills") or {}
    normalized_input = {k.lower(): float(v) for k, v in payload.current_skills.items()}

    comparisons = []
    norm_gaps = []
    strong, weak, missing = [], [], []
    cur_sum, req_sum = 0.0, 0.0

    for skill, req_val in req_skills.items():
        cur_val = normalized_input.get(skill.lower(), 0.0)
        gap = round(float(req_val) - cur_val, 2)
        pos_gap = max(0.0, gap)
        norm_gap_pct = round((pos_gap / float(req_val)) * 100.0, 2) if req_val else 0.0
        norm_gaps.append(norm_gap_pct)
        cur_sum += min(cur_val, float(req_val))
        req_sum += float(req_val)

        if cur_val == 0:
            status = "missing"
            missing.append(skill)
        elif gap <= 10:
            status = "strong"
            strong.append(skill)
        else:
            status = "weak"
            weak.append(skill)

        comparisons.append(
            {
                "skill": skill,
                "current": cur_val,
                "required": req_val,
                "gap": gap,
                "normalized_gap_percent": norm_gap_pct,
                "status": status,
            }
        )

    return {
        "status": "OK",
        "career_title": career["title"],
        "overall_skill_score": round((cur_sum / req_sum) * 100.0, 2) if req_sum else 0.0,
        "overall_gap_percentage": round(sum(norm_gaps) / len(norm_gaps), 2) if norm_gaps else 0.0,
        "strong_skills": strong,
        "weak_skills": weak,
        "missing_skills": missing,
        "comparisons": comparisons,
    }


async def tool_recommend_careers(payload: RecommendCareersInput) -> Dict[str, Any]:
    norm_skills = {k.lower(): float(v) for k, v in payload.current_skills.items()}
    rankings = []
    for career in SEED_CAREERS:
        req = career.get("required_skills") or {}
        ratios = [min(1.0, norm_skills.get(s.lower(), 0.0) / float(v)) for s, v in req.items()]
        skill_score = (sum(ratios) / len(ratios)) * 100.0 if ratios else 0.0

        haystack = f"{career['title']} {career['description']} {' '.join(req.keys())}".lower()
        interest_hits = sum(1 for i in payload.interests if i.lower() in haystack)
        interest_score = (interest_hits / len(payload.interests)) * 100.0 if payload.interests else 50.0

        branches = [b.lower() for b in career.get("relevant_branches", [])]
        edu_score = 100.0 if any(b in payload.branch.lower() for b in branches) else 60.0

        compat = round(0.65 * skill_score + 0.20 * interest_score + 0.15 * edu_score, 2)
        rankings.append(
            {
                "career_id": career["id"],
                "title": career["title"],
                "compatibility_percentage": compat,
                "missing_skills": [s for s in req if norm_skills.get(s.lower(), 0.0) == 0],
            }
        )
    rankings.sort(key=lambda r: r["compatibility_percentage"], reverse=True)
    return {"status": "OK", "recommendations": rankings}


async def tool_generate_learning_roadmap(payload: GenerateRoadmapInput) -> Dict[str, Any]:
    from app.services.roadmap_service import _build_structured_curriculum_fallback

    career_res = await tool_get_career_requirements(
        CareerRequirementsInput(career_title_or_slug=payload.career_title)
    )
    if career_res.get("status") != "OK":
        return career_res
    roadmap = _build_structured_curriculum_fallback(
        career_res["career"],
        payload.weak_skills,
        payload.missing_skills,
        payload.target_weeks,
        payload.weekly_hours,
    )
    return {"status": "OK", "roadmap": roadmap}


async def tool_search_learning_resources(payload: SearchResourcesInput) -> Dict[str, Any]:
    resources = SEED_RESOURCES
    data_source = "seed_catalog"
    try:
        db = await _get_mongo_db()
        if db is not None:
            db_res = await db["learning_resources"].find({}, {"_id": 0}).to_list(length=200)
            if db_res:
                resources = db_res
                data_source = "mongodb_atlas"
    except Exception:
        pass

    results = []
    for r in resources:
        if payload.category and r.get("category", "").lower() != payload.category.strip().lower():
            continue
        if payload.level and r.get("level", "").lower() != payload.level.strip().lower():
            continue
        if payload.query:
            q = payload.query.strip().lower()
            blob = f"{r.get('title', '')} {r.get('description', '')} {r.get('category', '')}".lower()
            if q not in blob:
                continue
        results.append(r)

    return {"status": "OK", "data_source": data_source, "count": len(results), "resources": results}
