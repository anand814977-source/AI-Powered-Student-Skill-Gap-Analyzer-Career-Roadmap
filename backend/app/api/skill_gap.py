"""Skill gap analysis endpoints."""

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import require_student
from app.database.connection import get_database
from app.integrations.n8n_service import N8NTriggerPayload, n8n_service
from app.schemas.analysis import SkillGapAnalyzeRequest, SkillGapReportOut
from app.services.skill_gap_service import analyze_student_skill_gap

router = APIRouter(prefix="/api/skill-gap", tags=["Skill Gap Analyzer"])


@router.post("/analyze", response_model=SkillGapReportOut)
async def run_skill_gap_analysis(
    payload: SkillGapAnalyzeRequest,
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> SkillGapReportOut:
    """Calculate verified skill gaps against target career and explain via Gemini + RAG."""
    report = await analyze_student_skill_gap(
        db=db,
        user=current_user,
        career_id=payload.career_id,
        career_title=payload.career_title,
        include_ai_explanation=payload.include_ai_explanation,
    )

    await n8n_service.trigger_workflow(
        N8NTriggerPayload(
            event_type="skill_gap_analyzed",
            user_id=current_user["id"],
            student_email=current_user.get("email"),
            data={
                "report_id": report.id,
                "career_title": report.career_title,
                "overall_gap_percentage": report.overall_gap_percentage,
                "missing_skills": report.missing_skills,
            },
        ),
        db=db,
    )
    return report


@router.get("/report")
async def get_skill_gap_reports(
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Fetch the student's latest and historical skill gap reports."""
    reports = (
        await db["skill_gap_reports"]
        .find({"user_id": current_user["id"]}, {"_id": 0})
        .sort("created_at", -1)
        .to_list(length=20)
    )
    if not reports:
        return {"latest": None, "history": []}
    return {"latest": reports[0], "history": reports}
