"""Transparent Career Recommendation scoring engine with Gemini + RAG explanations."""

import logging
from typing import Any, Dict, List

from app.ai.gemini_service import GeminiExecutionError, GeminiNotConfiguredError, gemini_service
from app.rag.rag_service import rag_service
from app.schemas.analysis import CareerMatchOut
from app.services.assessment_service import get_student_effective_skills
from app.utils.helpers import new_id, utc_now_iso

logger = logging.getLogger("skillgap.services.career")


def _compute_interest_score(interests: List[str], career: Dict[str, Any]) -> float:
    if not interests:
        return 50.0  # neutral baseline if student hasn't listed interests yet
    haystack = " ".join(
        [
            career.get("title", ""),
            career.get("description", ""),
            " ".join(career.get("required_skills", {}).keys()),
            " ".join(career.get("career_opportunities", [])),
        ]
    ).lower()
    hits = 0
    for item in interests:
        tokens = [t.strip().lower() for t in item.replace("/", " ").split() if len(t.strip()) > 2]
        if any(tok in haystack for tok in tokens):
            hits += 1
    return round(min(100.0, (hits / max(1, len(interests))) * 100.0), 2)


def _compute_education_score(branch: str, career: Dict[str, Any]) -> float:
    branches = [b.lower() for b in (career.get("relevant_branches") or [])]
    if not branch or not branches:
        return 60.0
    b_low = branch.lower()
    if any(b in b_low or b_low in b for b in branches):
        return 100.0
    if any(k in b_low for k in ("computer", "cs", "it", "software", "data", "ai", "ece")):
        return 75.0
    return 50.0


async def generate_career_recommendations(
    db: Any,
    user: Dict[str, Any],
    include_ai_explanation: bool = False,
) -> Dict[str, Any]:
    """Rank all available career roles using transparent weighted backend compatibility."""
    careers = await db["career_roles"].find({}).to_list(length=100)
    effective_skills = await get_student_effective_skills(db, user)
    interests = user.get("career_interests") or []
    branch = user.get("branch") or ""

    matches: List[CareerMatchOut] = []
    for career in careers:
        req_skills: Dict[str, int] = career.get("required_skills") or {}
        strong_matching: List[str] = []
        missing: List[str] = []
        suggestions: List[str] = []
        attainment_ratios: List[float] = []

        for skill_name, req_level in req_skills.items():
            req_f = float(req_level)
            matched = effective_skills.get(skill_name.lower())
            cur_f = float(matched["level"]) if matched else 0.0
            ratio = min(1.0, cur_f / req_f) if req_f > 0 else 1.0
            attainment_ratios.append(ratio)

            if cur_f >= req_f * 0.75:
                strong_matching.append(skill_name)
            elif cur_f == 0:
                missing.append(skill_name)
                suggestions.append(f"Build foundational proficiency in {skill_name} (target {int(req_f)}%).")
            else:
                suggestions.append(
                    f"Improve {skill_name} from {int(cur_f)}% toward the {int(req_f)}% role benchmark."
                )

        skill_match_score = (
            round((sum(attainment_ratios) / len(attainment_ratios)) * 100.0, 2)
            if attainment_ratios
            else 0.0
        )
        interest_score = _compute_interest_score(interests, career)
        education_score = _compute_education_score(branch, career)

        compatibility = round(
            0.65 * skill_match_score + 0.20 * interest_score + 0.15 * education_score,
            2,
        )

        matches.append(
            CareerMatchOut(
                career_id=career["id"],
                slug=career["slug"],
                title=career["title"],
                description=career["description"],
                required_skills=req_skills,
                compatibility_percentage=compatibility,
                skill_match_score=skill_match_score,
                interest_match_score=interest_score,
                education_match_score=education_score,
                strong_matching_skills=strong_matching,
                missing_skills=missing,
                improvement_suggestions=suggestions[:5],
                recommended_courses=career.get("recommended_courses") or [],
                career_opportunities=career.get("career_opportunities") or [],
                ai_explanation=None,
            )
        )

    matches.sort(key=lambda m: m.compatibility_percentage, reverse=True)

    ai_status = "NOT_REQUESTED"
    if include_ai_explanation and matches:
        if not gemini_service.is_configured():
            ai_status = "NOT_CONFIGURED"
        else:
            top_match = matches[0]
            try:
                rag_res = await rag_service.retrieve_relevant_documents(
                    db, query=f"{top_match.title} career overview skills", top_k=3
                )
                ai_res = await gemini_service.explain_career_recommendation(
                    db=db,
                    user_id=user["id"],
                    student_profile={
                        "branch": branch,
                        "academic_year": user.get("academic_year"),
                        "interests": interests,
                        "skills": {v["name"]: v["level"] for v in effective_skills.values()},
                    },
                    career_match=top_match.model_dump(),
                    rag_context=rag_res.get("documents", []),
                )
                top_match.ai_explanation = ai_res["data"]["suitability_summary"]
                ai_status = "GENERATED"
            except (GeminiNotConfiguredError, GeminiExecutionError) as exc:
                logger.warning("Gemini career explanation failed: %s", exc)
                ai_status = "ERROR"

    now = utc_now_iso()
    record = {
        "id": new_id(),
        "user_id": user["id"],
        "recommendations": [m.model_dump() for m in matches],
        "ai_status": ai_status,
        "created_at": now,
    }
    await db["career_recommendations"].insert_one(record)
    return {
        "id": record["id"],
        "ai_status": ai_status,
        "recommendations": [m.model_dump() for m in matches],
        "created_at": now,
    }
