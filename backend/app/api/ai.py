"""Dedicated AI endpoints backed by Google Gemini API and RAG retrieval."""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.ai.gemini_service import GeminiExecutionError, GeminiNotConfiguredError, gemini_service
from app.core.config import get_settings
from app.core.rate_limit import rate_limit_ai
from app.core.security import require_student
from app.database.connection import db_manager, get_database
from app.integrations.n8n_service import n8n_service
from app.integrations.openclaw_service import openclaw_service
from app.rag.rag_service import rag_service
from app.services.assessment_service import get_student_effective_skills
from app.services.career_service import generate_career_recommendations
from app.services.roadmap_service import generate_roadmap_for_student
from app.services.skill_gap_service import analyze_student_skill_gap

router = APIRouter(prefix="/api/ai", tags=["AI & RAG"])


class AISkillAnalysisRequest(BaseModel):
    career_id: Optional[str] = None
    career_title: Optional[str] = None


class AICareerExplanationRequest(BaseModel):
    career_id: Optional[str] = None


class AIRoadmapRequest(BaseModel):
    career_id: Optional[str] = None
    career_title: Optional[str] = None
    weekly_hours: int = Field(default=12, ge=2, le=60)
    target_weeks: int = Field(default=12, ge=4, le=52)
    confirm_overwrite: bool = False


def _ensure_gemini_configured() -> None:
    if not gemini_service.is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Gemini API is NOT CONFIGURED. Set GEMINI_API_KEY in .env to run live AI endpoints.",
        )


@router.get("/status")
async def get_ai_and_integration_status() -> Dict[str, Any]:
    """Report authentic runtime configuration status of Gemini, MongoDB, n8n, and OpenClaw."""
    settings = get_settings()
    db_status = await db_manager.ping()
    return {
        "gemini": {
            "configured": gemini_service.is_configured(),
            "model": settings.GEMINI_MODEL if gemini_service.is_configured() else None,
            "embedding_model": settings.GEMINI_EMBEDDING_MODEL if gemini_service.is_configured() else None,
            "status": "READY" if gemini_service.is_configured() else "NOT_CONFIGURED",
        },
        "database": db_status,
        "n8n": {
            "configured": n8n_service.is_configured(),
            "status": "READY" if n8n_service.is_configured() else "NOT_CONFIGURED",
        },
        "openclaw": openclaw_service.get_status(),
    }


@router.post("/skill-analysis")
async def ai_skill_analysis(
    payload: AISkillAnalysisRequest,
    _rl: None = Depends(rate_limit_ai),
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Run verified skill gap calculation and require live Gemini + RAG explanation."""
    _ensure_gemini_configured()
    report = await analyze_student_skill_gap(
        db=db,
        user=current_user,
        career_id=payload.career_id,
        career_title=payload.career_title,
        include_ai_explanation=True,
    )
    if report.ai_status == "ERROR":
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(report.ai_explanation or {}).get("error", "Gemini explanation failed."),
        )
    return report.model_dump()


@router.post("/career-explanation")
async def ai_career_explanation(
    payload: AICareerExplanationRequest,
    _rl: None = Depends(rate_limit_ai),
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Generate a live Gemini + RAG career suitability explanation."""
    _ensure_gemini_configured()
    rec_data = await generate_career_recommendations(db, current_user, include_ai_explanation=False)
    matches = rec_data.get("recommendations", [])
    if not matches:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No careers available.")

    selected = matches[0]
    if payload.career_id:
        found = next((m for m in matches if m["career_id"] == payload.career_id), None)
        if not found:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career not found.")
        selected = found

    effective = await get_student_effective_skills(db, current_user)
    rag_res = await rag_service.retrieve_relevant_documents(
        db, query=f"{selected['title']} career path skills", top_k=4
    )
    try:
        ai_res = await gemini_service.explain_career_recommendation(
            db=db,
            user_id=current_user["id"],
            student_profile={
                "branch": current_user.get("branch"),
                "academic_year": current_user.get("academic_year"),
                "interests": current_user.get("career_interests"),
                "skills": {v["name"]: v["level"] for v in effective.values()},
            },
            career_match=selected,
            rag_context=rag_res.get("documents", []),
        )
    except (GeminiNotConfiguredError, GeminiExecutionError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return {
        "career": selected,
        "explanation": ai_res["data"],
        "model": ai_res["model"],
        "token_usage": ai_res["token_usage"],
        "rag_mode": rag_res.get("mode"),
        "rag_sources": [
            {"title": d.get("title"), "source": d.get("source")}
            for d in rag_res.get("documents", [])
        ],
    }


@router.post("/roadmap-generation")
async def ai_roadmap_generation(
    payload: AIRoadmapRequest,
    _rl: None = Depends(rate_limit_ai),
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Generate a personalized roadmap requiring live Gemini + RAG execution."""
    _ensure_gemini_configured()
    roadmap = await generate_roadmap_for_student(
        db=db,
        user=current_user,
        career_id=payload.career_id,
        career_title=payload.career_title,
        weekly_hours=payload.weekly_hours,
        target_weeks=payload.target_weeks,
        confirm_overwrite=payload.confirm_overwrite,
    )
    if roadmap.get("ai_status") != "GENERATED":
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini roadmap generation failed validation or execution.",
        )
    roadmap.pop("_id", None)
    return roadmap


@router.post("/learning-suggestions")
async def ai_learning_suggestions(
    career_title: str = "Full Stack Developer",
    _rl: None = Depends(rate_limit_ai),
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    _ensure_gemini_configured()
    gap = await analyze_student_skill_gap(
        db=db, user=current_user, career_title=career_title, include_ai_explanation=False
    )
    try:
        res = await gemini_service.generate_learning_suggestions(
            db=db,
            user_id=current_user["id"],
            weak_skills=gap.weak_skills,
            missing_skills=gap.missing_skills,
            career_title=gap.career_title,
        )
        return res
    except (GeminiNotConfiguredError, GeminiExecutionError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/performance-analysis")
async def ai_performance_analysis(
    _rl: None = Depends(rate_limit_ai),
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    _ensure_gemini_configured()
    history = (
        await db["assessments"]
        .find({"user_id": current_user["id"]}, {"_id": 0, "answers": 0, "question_reviews": 0})
        .sort("created_at", -1)
        .to_list(length=20)
    )
    try:
        return await gemini_service.analyze_student_performance(
            db=db,
            user_id=current_user["id"],
            assessment_history=history,
        )
    except (GeminiNotConfiguredError, GeminiExecutionError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
