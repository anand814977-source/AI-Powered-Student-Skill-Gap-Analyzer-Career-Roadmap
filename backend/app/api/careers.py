"""Career roles, recommendations, and career goal selection endpoints."""

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import require_student
from app.database.connection import get_database
from app.schemas.analysis import CareerRecommendRequest, SelectCareerGoalRequest
from app.services.career_service import generate_career_recommendations
from app.utils.helpers import utc_now_iso

router = APIRouter(prefix="/api/careers", tags=["Career Recommendations"])


@router.get("")
async def list_careers(db: Any = Depends(get_database)) -> Dict[str, Any]:
    """Return all available career roles."""
    careers = await db["career_roles"].find({}, {"_id": 0}).sort("title", 1).to_list(length=100)
    return {"count": len(careers), "careers": careers}


@router.post("/recommend")
async def recommend_careers(
    payload: CareerRecommendRequest = CareerRecommendRequest(),
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Compute transparent career compatibility rankings and optional Gemini explanation."""
    return await generate_career_recommendations(
        db=db,
        user=current_user,
        include_ai_explanation=payload.include_ai_explanation,
    )


@router.post("/select-goal")
async def select_career_goal(
    payload: SelectCareerGoalRequest,
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Save the student's selected target career goal."""
    career = await db["career_roles"].find_one({"id": payload.career_id}, {"_id": 0})
    if not career:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career role not found.")
    await db["users"].update_one(
        {"id": current_user["id"]},
        {"$set": {"target_career_id": career["id"], "updated_at": utc_now_iso()}},
    )
    return {"message": f"Target career set to {career['title']}.", "target_career": career}


@router.get("/{career_id}")
async def get_career_details(
    career_id: str,
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Return details for a specific career role by id or slug."""
    career = await db["career_roles"].find_one(
        {"$or": [{"id": career_id}, {"slug": career_id}]}, {"_id": 0}
    )
    if not career:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career role not found.")
    return career
