"""Administrator dashboard, student management, career, skill, and resource management APIs."""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import require_admin
from app.database.connection import get_database
from app.schemas.analysis import (
    CareerCreateRequest,
    CareerUpdateRequest,
    ResourceManageRequest,
    SkillManageRequest,
)
from app.utils.helpers import new_id, utc_now_iso

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/dashboard")
async def admin_dashboard(
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Return live platform-wide analytics for administrators."""
    total_students = await db["users"].count_documents({"role": "student"})
    total_assessments = await db["assessments"].count_documents({})
    total_careers = await db["career_roles"].count_documents({})
    total_resources = await db["learning_resources"].count_documents({})
    total_roadmaps = await db["roadmaps"].count_documents({})
    total_gap_reports = await db["skill_gap_reports"].count_documents({})
    ai_calls = await db["ai_usage_logs"].count_documents({})

    assessments = await db["assessments"].find({}, {"_id": 0, "category": 1, "score_percentage": 1}).to_list(length=1000)
    category_stats: Dict[str, Dict[str, float]] = {}
    for a in assessments:
        cat = a.get("category", "Other")
        bucket = category_stats.setdefault(cat, {"count": 0, "score_sum": 0.0})
        bucket["count"] += 1
        bucket["score_sum"] += float(a.get("score_percentage", 0.0))

    analytics_by_category = [
        {
            "category": cat,
            "attempts": int(vals["count"]),
            "average_score": round(vals["score_sum"] / vals["count"], 2) if vals["count"] else 0.0,
        }
        for cat, vals in category_stats.items()
    ]

    avg_score = (
        round(sum(float(a.get("score_percentage", 0.0)) for a in assessments) / len(assessments), 2)
        if assessments
        else 0.0
    )

    return {
        "metrics": {
            "total_students": total_students,
            "total_assessments": total_assessments,
            "average_assessment_score": avg_score,
            "total_careers": total_careers,
            "total_resources": total_resources,
            "total_roadmaps": total_roadmaps,
            "total_gap_reports": total_gap_reports,
            "total_ai_logs": ai_calls,
        },
        "category_analytics": analytics_by_category,
    }


@router.get("/students")
async def list_students(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None),
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    filt: Dict[str, Any] = {"role": "student"}
    if search:
        filt["$or"] = [
            {"full_name": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}},
            {"college_name": {"$regex": search, "$options": "i"}},
        ]
    total = await db["users"].count_documents(filt)
    students = (
        await db["users"]
        .find(filt, {"_id": 0, "password_hash": 0})
        .sort("created_at", -1)
        .skip((page - 1) * limit)
        .limit(limit)
        .to_list(length=limit)
    )
    return {"page": page, "limit": limit, "total": total, "students": students}


@router.patch("/students/{student_id}/status")
async def toggle_student_status(
    student_id: str,
    is_active: bool = Query(...),
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    student = await db["users"].find_one({"id": student_id, "role": "student"})
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    await db["users"].update_one(
        {"id": student_id},
        {"$set": {"is_active": is_active, "updated_at": utc_now_iso()}},
    )
    return {"id": student_id, "is_active": is_active}


@router.get("/assessments")
async def list_all_assessments(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=25, ge=1, le=100),
    category: Optional[str] = Query(default=None),
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    filt: Dict[str, Any] = {}
    if category:
        filt["category"] = category
    total = await db["assessments"].count_documents(filt)
    records = (
        await db["assessments"]
        .find(filt, {"_id": 0, "answers": 0, "question_reviews": 0})
        .sort("created_at", -1)
        .skip((page - 1) * limit)
        .limit(limit)
        .to_list(length=limit)
    )
    return {"page": page, "limit": limit, "total": total, "assessments": records}


@router.post("/careers", status_code=status.HTTP_201_CREATED)
async def create_career(
    payload: CareerCreateRequest,
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    existing = await db["career_roles"].find_one({"slug": payload.slug.strip().lower()})
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Career slug already exists.")
    now = utc_now_iso()
    doc = {
        "id": new_id(),
        "title": payload.title.strip(),
        "slug": payload.slug.strip().lower(),
        "description": payload.description.strip(),
        "required_skills": payload.required_skills,
        "recommended_courses": payload.recommended_courses,
        "career_opportunities": payload.career_opportunities,
        "relevant_branches": payload.relevant_branches,
        "salary_range": payload.salary_range,
        "is_seed": False,
        "created_at": now,
        "updated_at": now,
    }
    await db["career_roles"].insert_one(doc)
    doc.pop("_id", None)
    return doc


@router.put("/careers/{career_id}")
async def update_career(
    career_id: str,
    payload: CareerUpdateRequest,
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    existing = await db["career_roles"].find_one({"id": career_id})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career role not found.")
    updates: Dict[str, Any] = {"updated_at": utc_now_iso()}
    for field in (
        "title",
        "description",
        "required_skills",
        "recommended_courses",
        "career_opportunities",
        "relevant_branches",
        "salary_range",
    ):
        val = getattr(payload, field)
        if val is not None:
            updates[field] = val
    await db["career_roles"].update_one({"id": career_id}, {"$set": updates})
    return await db["career_roles"].find_one({"id": career_id}, {"_id": 0})


@router.delete("/careers/{career_id}")
async def delete_career(
    career_id: str,
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, str]:
    res = await db["career_roles"].delete_one({"id": career_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career role not found.")
    return {"message": "Career role deleted."}


@router.get("/skills")
async def list_skills(
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    items = await db["skills"].find({}, {"_id": 0}).sort("name", 1).to_list(length=200)
    return {"count": len(items), "skills": items}


@router.post("/skills", status_code=status.HTTP_201_CREATED)
async def create_skill(
    payload: SkillManageRequest,
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    existing = await db["skills"].find_one({"name": payload.name.strip()})
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skill already exists.")
    now = utc_now_iso()
    doc = {
        "id": new_id(),
        "name": payload.name.strip(),
        "category": payload.category.strip(),
        "description": payload.description.strip(),
        "is_seed": False,
        "created_at": now,
    }
    await db["skills"].insert_one(doc)
    doc.pop("_id", None)
    return doc


@router.delete("/skills/{skill_id}")
async def delete_skill(
    skill_id: str,
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, str]:
    res = await db["skills"].delete_one({"id": skill_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found.")
    return {"message": "Skill deleted."}


@router.post("/resources", status_code=status.HTTP_201_CREATED)
async def create_resource(
    payload: ResourceManageRequest,
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    now = utc_now_iso()
    doc = {
        "id": new_id(),
        "title": payload.title.strip(),
        "category": payload.category.strip(),
        "provider": payload.provider.strip(),
        "level": payload.level,
        "url": payload.url.strip(),
        "resource_type": payload.resource_type.strip(),
        "description": payload.description.strip(),
        "is_seed": False,
        "created_at": now,
        "updated_at": now,
    }
    await db["learning_resources"].insert_one(doc)
    doc.pop("_id", None)
    return doc


@router.put("/resources/{resource_id}")
async def update_resource(
    resource_id: str,
    payload: ResourceManageRequest,
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    existing = await db["learning_resources"].find_one({"id": resource_id})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found.")
    updates = {
        "title": payload.title.strip(),
        "category": payload.category.strip(),
        "provider": payload.provider.strip(),
        "level": payload.level,
        "url": payload.url.strip(),
        "resource_type": payload.resource_type.strip(),
        "description": payload.description.strip(),
        "updated_at": utc_now_iso(),
    }
    await db["learning_resources"].update_one({"id": resource_id}, {"$set": updates})
    return await db["learning_resources"].find_one({"id": resource_id}, {"_id": 0})


@router.delete("/resources/{resource_id}")
async def delete_resource(
    resource_id: str,
    _admin: Dict[str, Any] = Depends(require_admin),
    db: Any = Depends(get_database),
) -> Dict[str, str]:
    res = await db["learning_resources"].delete_one({"id": resource_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found.")
    return {"message": "Learning resource deleted."}
