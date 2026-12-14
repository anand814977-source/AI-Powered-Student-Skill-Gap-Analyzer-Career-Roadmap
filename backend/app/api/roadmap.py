"""Personalized Career Roadmap & Learning Progress endpoints."""

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import require_student
from app.database.connection import get_database
from app.integrations.n8n_service import N8NTriggerPayload, n8n_service
from app.schemas.analysis import RoadmapGenerateRequest, RoadmapProgressUpdateRequest
from app.services.roadmap_service import (
    generate_roadmap_for_student,
    update_roadmap_task_progress,
)

router = APIRouter(prefix="/api/roadmap", tags=["Career Roadmap"])


@router.post("/generate", status_code=status.HTTP_201_CREATED)
async def generate_roadmap(
    payload: RoadmapGenerateRequest,
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Generate and persist a personalized Beginner/Intermediate/Advanced learning roadmap."""
    roadmap = await generate_roadmap_for_student(
        db=db,
        user=current_user,
        career_id=payload.career_id,
        career_title=payload.career_title,
        weekly_hours=payload.weekly_hours,
        target_weeks=payload.target_weeks,
        confirm_overwrite=payload.confirm_overwrite,
    )
    await n8n_service.trigger_workflow(
        N8NTriggerPayload(
            event_type="roadmap_generated",
            user_id=current_user["id"],
            student_email=current_user.get("email"),
            data={
                "roadmap_id": roadmap["id"],
                "career_title": roadmap["career_title"],
                "total_tasks": roadmap["total_tasks"],
            },
        ),
        db=db,
    )
    roadmap.pop("_id", None)
    return roadmap


@router.get("")
async def list_student_roadmaps(
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Return all roadmaps belonging to the authenticated student."""
    roadmaps = (
        await db["roadmaps"]
        .find({"user_id": current_user["id"]}, {"_id": 0})
        .sort("updated_at", -1)
        .to_list(length=20)
    )
    return {
        "count": len(roadmaps),
        "active_roadmap": roadmaps[0] if roadmaps else None,
        "roadmaps": roadmaps,
    }


@router.put("/progress")
async def update_progress(
    payload: RoadmapProgressUpdateRequest,
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Update completion status of a roadmap task and recompute overall learning progress."""
    updated = await update_roadmap_task_progress(
        db=db,
        user=current_user,
        roadmap_id=payload.roadmap_id,
        task_id=payload.task_id,
        new_status=payload.status,
    )
    await n8n_service.trigger_workflow(
        N8NTriggerPayload(
            event_type="learning_progress_updated",
            user_id=current_user["id"],
            student_email=current_user.get("email"),
            data={
                "roadmap_id": updated["id"],
                "task_id": payload.task_id,
                "status": payload.status,
                "progress_percentage": updated["progress_percentage"],
            },
        ),
        db=db,
    )
    return updated


@router.get("/{roadmap_id}")
async def get_roadmap_by_id(
    roadmap_id: str,
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Retrieve a specific roadmap with strict ownership check."""
    roadmap = await db["roadmaps"].find_one({"id": roadmap_id}, {"_id": 0})
    if not roadmap:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found.")
    if roadmap["user_id"] != current_user["id"] and current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return roadmap
