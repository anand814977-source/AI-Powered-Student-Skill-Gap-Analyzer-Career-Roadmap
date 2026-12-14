"""Deterministic Skill Gap Analyzer paired with RAG + Google Gemini explanation."""

import logging
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status

from app.ai.gemini_service import GeminiExecutionError, GeminiNotConfiguredError, gemini_service
from app.rag.rag_service import rag_service
from app.schemas.analysis import SkillComparisonItem, SkillGapReportOut
from app.services.assessment_service import get_student_effective_skills
from app.utils.helpers import new_id, utc_now_iso

logger = logging.getLogger("skillgap.services.skill_gap")


async def resolve_career_role(
    db: Any, career_id: Optional[str] = None, career_title: Optional[str] = None
) -> Dict[str, Any]:
    if career_id:
        role = await db["career_roles"].find_one({"id": career_id})
        if role:
            return role
    if career_title:
        role = await db["career_roles"].find_one(
            {"title": {"$regex": f"^{career_title.strip()}$", "$options": "i"}}
        )
        if role:
            return role
    # Fallback to first career if neither was specified
    if not career_id and not career_title:
        roles = await db["career_roles"].find({}).to_list(length=1)
        if roles:
            return roles[0]
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Target career role not found.",
    )


async def analyze_student_skill_gap(
    db: Any,
    user: Dict[str, Any],
    career_id: Optional[str] = None,
    career_title: Optional[str] = None,
    include_ai_explanation: bool = True,
) -> SkillGapReportOut:
    """Compute deterministic skill gap metrics and optionally enrich with RAG + Gemini explanation."""
    target_id = career_id or user.get("target_career_id")
    career = await resolve_career_role(db, career_id=target_id, career_title=career_title)
    effective_skills = await get_student_effective_skills(db, user)

    required_skills: Dict[str, int] = career.get("required_skills") or {}
    if not required_skills:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected career has no required skills configured.",
        )

    comparisons: List[SkillComparisonItem] = []
    strong_skills: List[str] = []
    weak_skills: List[str] = []
    missing_skills: List[str] = []

    current_levels_sum = 0.0
    required_levels_sum = 0.0
    normalized_gaps: List[float] = []

    for skill_name, req_val in required_skills.items():
        req_float = float(req_val)
        matched = effective_skills.get(skill_name.lower())
        cur_float = float(matched["level"]) if matched else 0.0
        source = matched["source"] if matched else "missing"

        raw_gap = round(req_float - cur_float, 2)
        positive_gap = max(0.0, raw_gap)
        norm_gap_pct = round((positive_gap / req_float) * 100.0, 2) if req_float > 0 else 0.0
        normalized_gaps.append(norm_gap_pct)

        current_levels_sum += min(cur_float, req_float)
        required_levels_sum += req_float

        if cur_float == 0:
            skill_status = "missing"
            missing_skills.append(skill_name)
        elif raw_gap <= 10:
            skill_status = "strong"
            strong_skills.append(skill_name)
        elif raw_gap <= 25:
            skill_status = "moderate"
            weak_skills.append(skill_name)
        else:
            skill_status = "weak"
            weak_skills.append(skill_name)

        comparisons.append(
            SkillComparisonItem(
                skill=skill_name,
                current_level=round(cur_float, 2),
                required_level=round(req_float, 2),
                gap=raw_gap,
                normalized_gap_percent=norm_gap_pct,
                status=skill_status,
                source=source,
            )
        )

    overall_skill_score = (
        round((current_levels_sum / required_levels_sum) * 100.0, 2)
        if required_levels_sum > 0
        else 0.0
    )
    overall_gap_percentage = (
        round(sum(normalized_gaps) / len(normalized_gaps), 2) if normalized_gaps else 0.0
    )
    readiness_percentage = round(max(0.0, 100.0 - overall_gap_percentage), 2)

    # RAG retrieval for career & gap context
    rag_query = (
        f"{career['title']} required skills {' '.join(weak_skills + missing_skills)}"
    )
    rag_res = await rag_service.retrieve_relevant_documents(db, query=rag_query, top_k=4)
    rag_docs = rag_res.get("documents", [])

    ai_explanation: Optional[Dict[str, Any]] = None
    ai_status = "NOT_REQUESTED"
    if include_ai_explanation:
        if not gemini_service.is_configured():
            ai_status = "NOT_CONFIGURED"
        else:
            try:
                metrics_payload = {
                    "career_title": career["title"],
                    "overall_skill_score": overall_skill_score,
                    "overall_gap_percentage": overall_gap_percentage,
                    "readiness_percentage": readiness_percentage,
                    "strong_skills": strong_skills,
                    "weak_skills": weak_skills,
                    "missing_skills": missing_skills,
                    "comparisons": [c.model_dump() for c in comparisons],
                }
                ai_res = await gemini_service.explain_skill_gap(
                    db=db,
                    user_id=user["id"],
                    career_title=career["title"],
                    calculated_report=metrics_payload,
                    rag_context=rag_docs,
                )
                ai_explanation = ai_res["data"]
                ai_status = "GENERATED"
            except (GeminiNotConfiguredError, GeminiExecutionError) as exc:
                logger.warning("Gemini skill gap explanation unavailable: %s", exc)
                ai_status = "ERROR"
                ai_explanation = {"error": str(exc)}

    now = utc_now_iso()
    report_doc = {
        "id": new_id(),
        "user_id": user["id"],
        "career_id": career["id"],
        "career_title": career["title"],
        "overall_skill_score": overall_skill_score,
        "overall_gap_percentage": overall_gap_percentage,
        "readiness_percentage": readiness_percentage,
        "strong_skills": strong_skills,
        "weak_skills": weak_skills,
        "missing_skills": missing_skills,
        "comparisons": [c.model_dump() for c in comparisons],
        "ai_explanation": ai_explanation,
        "ai_status": ai_status,
        "rag_retrieval_mode": rag_res.get("mode"),
        "rag_sources": [
            {"title": d.get("title"), "source": d.get("source"), "score": d.get("score")}
            for d in rag_docs
        ],
        "created_at": now,
    }
    await db["skill_gap_reports"].insert_one(report_doc)
    return SkillGapReportOut(**report_doc)
