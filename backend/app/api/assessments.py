"""Skill assessment endpoints: categories, questions, submission, history, results."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import require_student
from app.database.connection import get_database
from app.integrations.n8n_service import N8NTriggerPayload, n8n_service
from app.schemas.assessment import AssessmentResultOut, AssessmentSubmissionRequest, QuestionOut
from app.services.assessment_service import CATEGORY_TO_SKILL, evaluate_and_save_assessment

router = APIRouter(prefix="/api/assessments", tags=["Skill Assessments"])


@router.get("")
async def list_assessments_and_questions(
    category: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Return available skill assessment categories and matching questions (without answer keys)."""
    filt: Dict[str, Any] = {}
    if category:
        filt["category"] = category
    if difficulty and difficulty != "mixed":
        filt["difficulty"] = difficulty

    docs = await db["questions"].find(filt, {"_id": 0, "correct_option": 0, "explanation": 0}).to_list(length=limit)
    questions = [
        QuestionOut(
            id=q["id"],
            category=q["category"],
            difficulty=q["difficulty"],
            prompt=q["prompt"],
            options=q["options"],
            tags=q.get("tags") or [],
        ).model_dump()
        for q in docs
    ]

    return {
        "categories": list(CATEGORY_TO_SKILL.keys()),
        "difficulties": ["mixed", "beginner", "intermediate", "advanced"],
        "count": len(questions),
        "questions": questions,
    }


@router.get("/history")
async def get_assessment_history(
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Return authenticated student's own assessment history."""
    records = (
        await db["assessments"]
        .find({"user_id": current_user["id"]}, {"_id": 0, "answers": 0})
        .sort("created_at", -1)
        .to_list(length=100)
    )
    return {"count": len(records), "assessments": records}


@router.post("/submit", response_model=AssessmentResultOut, status_code=status.HTTP_201_CREATED)
async def submit_assessment(
    payload: AssessmentSubmissionRequest,
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> AssessmentResultOut:
    """Evaluate student MCQ answers server-side and persist real computed score."""
    result = await evaluate_and_save_assessment(db, current_user, payload)

    # Trigger n8n assessment_completed webhook (safely logs NOT_CONFIGURED if unset)
    await n8n_service.trigger_workflow(
        N8NTriggerPayload(
            event_type="assessment_completed",
            user_id=current_user["id"],
            student_email=current_user.get("email"),
            data={
                "assessment_id": result.id,
                "category": result.category,
                "score_percentage": result.score_percentage,
                "correct_answers": result.correct_answers,
                "total_questions": result.total_questions,
            },
        ),
        db=db,
    )
    return result


@router.get("/{assessment_id}", response_model=AssessmentResultOut)
async def get_assessment_result(
    assessment_id: str,
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> AssessmentResultOut:
    """Retrieve a single assessment result with ownership verification."""
    record = await db["assessments"].find_one({"id": assessment_id}, {"_id": 0})
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assessment result not found.",
        )
    if record["user_id"] != current_user["id"] and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this assessment result.",
        )
    return AssessmentResultOut(**record)
