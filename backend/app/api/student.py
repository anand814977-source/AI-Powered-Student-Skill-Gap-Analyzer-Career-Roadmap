"""Student profile and live student dashboard endpoints."""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from app.api.auth import _to_public_user
from app.core.security import require_student
from app.database.connection import get_database
from app.schemas.auth import ProfileUpdateRequest, UserPublic
from app.services.assessment_service import get_student_effective_skills
from app.services.career_service import generate_career_recommendations
from app.utils.helpers import strip_mongo_id, utc_now_iso

router = APIRouter(prefix="/api/student", tags=["Student"])


@router.get("/profile", response_model=UserPublic)
async def get_student_profile(
    current_user: Dict[str, Any] = Depends(require_student),
) -> UserPublic:
    return _to_public_user(current_user)


@router.put("/profile", response_model=UserPublic)
async def update_student_profile(
    payload: ProfileUpdateRequest,
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> UserPublic:
    updates: Dict[str, Any] = {"updated_at": utc_now_iso()}
    if payload.full_name is not None:
        updates["full_name"] = payload.full_name.strip()
    if payload.college_name is not None:
        updates["college_name"] = payload.college_name.strip()
    if payload.branch is not None:
        updates["branch"] = payload.branch.strip()
    if payload.academic_year is not None:
        updates["academic_year"] = payload.academic_year.strip()
    if payload.technical_skills is not None:
        updates["technical_skills"] = payload.technical_skills
    if payload.career_interests is not None:
        updates["career_interests"] = [i.strip() for i in payload.career_interests if i.strip()]
    if payload.target_career_id is not None:
        updates["target_career_id"] = payload.target_career_id or None
    if payload.bio is not None:
        updates["bio"] = payload.bio.strip()

    await db["users"].update_one({"id": current_user["id"]}, {"$set": updates})
    updated = await db["users"].find_one({"id": current_user["id"]})
    return _to_public_user(updated)


@router.get("/dashboard")
async def get_student_dashboard(
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Aggregate real student metrics, assessment history, skill radar, gap, recommendations, and roadmap progress."""
    user_id = current_user["id"]

    assessments = (
        await db["assessments"]
        .find({"user_id": user_id}, {"_id": 0, "answers": 0, "question_reviews": 0})
        .sort("created_at", -1)
        .to_list(length=50)
    )
    effective_skills = await get_student_effective_skills(db, current_user)

    latest_gap = (
        await db["skill_gap_reports"]
        .find({"user_id": user_id}, {"_id": 0})
        .sort("created_at", -1)
        .to_list(length=1)
    )
    gap_report = latest_gap[0] if latest_gap else None

    latest_rec = (
        await db["career_recommendations"]
        .find({"user_id": user_id}, {"_id": 0})
        .sort("created_at", -1)
        .to_list(length=1)
    )
    if latest_rec:
        recommendations = latest_rec[0].get("recommendations", [])
    else:
        rec_result = await generate_career_recommendations(db, current_user, include_ai_explanation=False)
        recommendations = rec_result.get("recommendations", [])

    roadmaps = (
        await db["roadmaps"]
        .find({"user_id": user_id}, {"_id": 0})
        .sort("updated_at", -1)
        .to_list(length=5)
    )
    active_roadmap = roadmaps[0] if roadmaps else None

    completed_tasks = active_roadmap.get("completed_tasks", 0) if active_roadmap else 0
    total_tasks = active_roadmap.get("total_tasks", 0) if active_roadmap else 0
    pending_tasks = (
        (active_roadmap.get("pending_tasks", 0) + active_roadmap.get("in_progress_tasks", 0))
        if active_roadmap
        else 0
    )
    learning_progress = active_roadmap.get("progress_percentage", 0.0) if active_roadmap else 0.0

    # Overall skill score from verified assessments or effective skills
    if gap_report:
        overall_skill_score = gap_report.get("overall_skill_score", 0.0)
        skill_gap_pct = gap_report.get("overall_gap_percentage", 0.0)
    elif effective_skills:
        overall_skill_score = round(
            sum(v["level"] for v in effective_skills.values()) / len(effective_skills), 2
        )
        skill_gap_pct = round(max(0.0, 100.0 - overall_skill_score), 2)
    else:
        overall_skill_score = 0.0
        skill_gap_pct = 0.0

    top_career_compat = recommendations[0]["compatibility_percentage"] if recommendations else 0.0

    # Chart payloads derived strictly from DB records
    radar_data: List[Dict[str, Any]] = []
    if gap_report and gap_report.get("comparisons"):
        for c in gap_report["comparisons"]:
            radar_data.append(
                {
                    "skill": c["skill"],
                    "current": c["current_level"],
                    "required": c["required_level"],
                }
            )
    else:
        for v in list(effective_skills.values())[:8]:
            radar_data.append({"skill": v["name"], "current": v["level"], "required": 80})

    assessment_chart = [
        {
            "category": a["category"],
            "score": a["score_percentage"],
            "date": a["created_at"][:10],
        }
        for a in reversed(assessments[:10])
    ]

    compatibility_chart = [
        {
            "career": r["title"],
            "compatibility": r["compatibility_percentage"],
        }
        for r in recommendations[:7]
    ]

    progress_chart = []
    if active_roadmap and active_roadmap.get("tasks"):
        for lvl in ("beginner", "intermediate", "advanced"):
            lvl_tasks = [t for t in active_roadmap["tasks"] if t.get("level") == lvl]
            done = sum(1 for t in lvl_tasks if t.get("status") == "completed")
            progress_chart.append(
                {
                    "level": lvl.capitalize(),
                    "completed": done,
                    "remaining": max(0, len(lvl_tasks) - done),
                }
            )

    return {
        "student": _to_public_user(current_user).model_dump(),
        "stats": {
            "total_skills_assessed": len({a["category"] for a in assessments}),
            "total_assessments_taken": len(assessments),
            "overall_skill_score": overall_skill_score,
            "skill_gap_percentage": skill_gap_pct,
            "top_career_compatibility": top_career_compat,
            "learning_progress": learning_progress,
            "completed_tasks": completed_tasks,
            "pending_tasks": pending_tasks,
            "total_tasks": total_tasks,
        },
        "recommended_careers": recommendations[:4],
        "latest_skill_gap_report": strip_mongo_id(gap_report) if gap_report else None,
        "active_roadmap_summary": (
            {
                "id": active_roadmap["id"],
                "career_title": active_roadmap["career_title"],
                "progress_percentage": active_roadmap["progress_percentage"],
                "completed_tasks": completed_tasks,
                "pending_tasks": pending_tasks,
                "total_tasks": total_tasks,
            }
            if active_roadmap
            else None
        ),
        "assessment_history": assessments[:10],
        "charts": {
            "skill_radar": radar_data,
            "assessment_performance": assessment_chart,
            "career_compatibility": compatibility_chart,
            "learning_progress": progress_chart,
        },
    }
