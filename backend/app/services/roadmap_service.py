"""Personalized AI Career Roadmap generation and progress tracking service."""

import logging
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status

from app.ai.gemini_service import GeminiExecutionError, GeminiNotConfiguredError, gemini_service
from app.rag.rag_service import rag_service
from app.services.skill_gap_service import analyze_student_skill_gap, resolve_career_role
from app.utils.helpers import new_id, utc_now_iso

logger = logging.getLogger("skillgap.services.roadmap")


def _build_structured_curriculum_fallback(
    career: Dict[str, Any],
    weak_skills: List[str],
    missing_skills: List[str],
    target_weeks: int,
    weekly_hours: int,
) -> Dict[str, Any]:
    """Deterministic curriculum built from verified skill gaps when Gemini is not configured."""
    priority_skills = list(dict.fromkeys(missing_skills + weak_skills))
    if not priority_skills:
        priority_skills = list((career.get("required_skills") or {}).keys())[:4]

    req_keys = list((career.get("required_skills") or {}).keys())
    beginner_focus = priority_skills[:2] or req_keys[:2]
    inter_focus = priority_skills[2:4] or req_keys[2:4] or beginner_focus
    adv_focus = req_keys[-2:] if len(req_keys) >= 2 else req_keys

    levels = [
        {
            "level": "beginner",
            "summary": f"Establish core fundamentals and essential tooling for {career['title']}.",
            "focus_topics": [f"{s} Fundamentals & Core Syntax" for s in beginner_focus]
            + ["Version Control with Git", "Debugging & Clean Code Basics"],
            "tools": ["VS Code", "Git & GitHub", "Official Language Docs"],
            "mini_projects": [f"CLI Problem-Solving Toolkit using {beginner_focus[0]}"],
        },
        {
            "level": "intermediate",
            "summary": f"Apply {career['title']} frameworks, APIs, and data workflows in practical builds.",
            "focus_topics": [f"Applied {s} & Frameworks" for s in inter_focus]
            + ["Testing & Modular Architecture", "Database Integration"],
            "tools": ["Pytest / Jest", "REST APIs", "MongoDB / SQL Client"],
            "mini_projects": [f"End-to-End {career['title']} Mini Application with Persistence"],
        },
        {
            "level": "advanced",
            "summary": f"Deliver production-grade {career['title']} capstone projects and interview readiness.",
            "focus_topics": [f"Production {s} & Optimization" for s in adv_focus]
            + ["System Design & Scalability", "Technical Portfolio & Mock Interviews"],
            "tools": ["Docker", "CI/CD Pipelines", "Cloud Deployment"],
            "mini_projects": [f"Deployed {career['title']} Capstone Project with Automated Tests"],
        },
    ]

    tasks: List[Dict[str, Any]] = []
    phase_span = max(1, target_weeks // 3)
    courses = career.get("recommended_courses") or ["Official Documentation & Practice Labs"]

    for idx, skill in enumerate(beginner_focus):
        tasks.append(
            {
                "task_id": new_id(),
                "title": f"Master {skill} Fundamentals",
                "description": f"Complete core syntax, exercises, and foundational drills for {skill}.",
                "level": "beginner",
                "week_number": min(target_weeks, idx + 1),
                "estimated_hours": max(3, weekly_hours // 2),
                "resources": courses[:2],
                "status": "pending",
            }
        )
    tasks.append(
        {
            "task_id": new_id(),
            "title": "Build Beginner Practice Mini-Project",
            "description": f"Apply {', '.join(beginner_focus)} in a tested CLI or notebook project.",
            "level": "beginner",
            "week_number": min(target_weeks, phase_span),
            "estimated_hours": weekly_hours,
            "resources": courses[:1],
            "status": "pending",
        }
    )

    for idx, skill in enumerate(inter_focus):
        tasks.append(
            {
                "task_id": new_id(),
                "title": f"Applied {skill} & Integration Assignment",
                "description": f"Implement real-world patterns and automated tests using {skill}.",
                "level": "intermediate",
                "week_number": min(target_weeks, phase_span + idx + 1),
                "estimated_hours": max(4, weekly_hours // 2),
                "resources": courses[:2],
                "status": "pending",
            }
        )
    tasks.append(
        {
            "task_id": new_id(),
            "title": f"Ship Intermediate {career['title']} Project",
            "description": "Combine backend/data pipelines and documentation into a working prototype.",
            "level": "intermediate",
            "week_number": min(target_weeks, phase_span * 2),
            "estimated_hours": weekly_hours,
            "resources": courses[:2],
            "status": "pending",
        }
    )

    tasks.append(
        {
            "task_id": new_id(),
            "title": f"Production Capstone for {career['title']}",
            "description": f"Build, containerize, and deploy a portfolio capstone covering {', '.join(adv_focus)}.",
            "level": "advanced",
            "week_number": max(1, target_weeks - 1),
            "estimated_hours": weekly_hours,
            "resources": courses[:2],
            "status": "pending",
        }
    )
    tasks.append(
        {
            "task_id": new_id(),
            "title": "Portfolio Review & Technical Interview Prep",
            "description": "Polish GitHub README, architecture diagrams, and solve timed role-specific interviews.",
            "level": "advanced",
            "week_number": target_weeks,
            "estimated_hours": weekly_hours,
            "resources": ["System Design & Interview Prep Checklist"],
            "status": "pending",
        }
    )

    months = max(1, round(target_weeks / 4))
    milestones = [
        {
            "month": m,
            "title": f"Month {m} Milestone",
            "deliverable": (
                "Core fundamentals & practice repo"
                if m == 1
                else ("Functional intermediate project" if m == 2 else "Deployed capstone & interview readiness")
            ),
        }
        for m in range(1, months + 1)
    ]

    return {
        "career_title": career["title"],
        "overview": (
            f"Structured {target_weeks}-week roadmap ({weekly_hours} hrs/week) targeting your verified "
            f"skill gaps ({', '.join(priority_skills)}) for {career['title']}."
        ),
        "estimated_duration_weeks": target_weeks,
        "levels": levels,
        "weekly_goals": [
            f"Week 1-{phase_span}: Close foundational gaps in {', '.join(beginner_focus)}",
            f"Week {phase_span + 1}-{phase_span * 2}: Build intermediate applied projects",
            f"Week {phase_span * 2 + 1}-{target_weeks}: Finalize capstone, deployment & interview prep",
        ],
        "monthly_milestones": milestones,
        "tasks": tasks,
        "project_suggestions": [
            f"{career['title']} Starter Portfolio Project",
            f"Production-Ready {career['title']} Capstone with Automated Tests",
        ],
        "referenced_sources": [],
    }


def _recompute_progress(tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(tasks)
    completed = sum(1 for t in tasks if t.get("status") == "completed")
    in_progress = sum(1 for t in tasks if t.get("status") == "in_progress")
    pending = sum(1 for t in tasks if t.get("status") == "pending")
    pct = round((completed / total) * 100.0, 2) if total > 0 else 0.0
    return {
        "total_tasks": total,
        "completed_tasks": completed,
        "in_progress_tasks": in_progress,
        "pending_tasks": pending,
        "progress_percentage": pct,
    }


async def generate_roadmap_for_student(
    db: Any,
    user: Dict[str, Any],
    career_id: Optional[str] = None,
    career_title: Optional[str] = None,
    weekly_hours: int = 12,
    target_weeks: int = 12,
    confirm_overwrite: bool = False,
) -> Dict[str, Any]:
    """Generate and persist a personalized roadmap, protecting existing progress unless confirmed."""
    target_id = career_id or user.get("target_career_id")
    career = await resolve_career_role(db, career_id=target_id, career_title=career_title)

    # Check if student already has a roadmap with completed/in-progress tasks for this career
    existing_roadmaps = (
        await db["roadmaps"]
        .find({"user_id": user["id"], "career_id": career["id"]})
        .sort("created_at", -1)
        .to_list(length=1)
    )
    if existing_roadmaps and not confirm_overwrite:
        existing = existing_roadmaps[0]
        completed_count = sum(
            1 for t in existing.get("tasks", []) if t.get("status") in ("completed", "in_progress")
        )
        if completed_count > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "An active roadmap with saved learning progress already exists for this career. "
                    "Pass confirm_overwrite=true to regenerate without losing awareness."
                ),
            )

    gap_report = await analyze_student_skill_gap(
        db=db,
        user=user,
        career_id=career["id"],
        include_ai_explanation=False,
    )

    rag_res = await rag_service.retrieve_relevant_documents(
        db,
        query=f"{career['title']} learning roadmap {' '.join(gap_report.missing_skills + gap_report.weak_skills)}",
        top_k=4,
    )
    rag_docs = rag_res.get("documents", [])

    ai_status = "NOT_CONFIGURED"
    roadmap_payload: Dict[str, Any]
    if gemini_service.is_configured():
        try:
            ai_res = await gemini_service.generate_personalized_roadmap(
                db=db,
                user_id=user["id"],
                career_title=career["title"],
                skill_gap_summary={
                    "overall_skill_score": gap_report.overall_skill_score,
                    "overall_gap_percentage": gap_report.overall_gap_percentage,
                    "strong_skills": gap_report.strong_skills,
                    "weak_skills": gap_report.weak_skills,
                    "missing_skills": gap_report.missing_skills,
                },
                weekly_hours=weekly_hours,
                target_weeks=target_weeks,
                rag_context=rag_docs,
            )
            roadmap_payload = ai_res["data"]
            for t in roadmap_payload.get("tasks", []):
                t["task_id"] = new_id()
                t["status"] = "pending"
            ai_status = "GENERATED"
        except (GeminiNotConfiguredError, GeminiExecutionError) as exc:
            logger.warning("Gemini roadmap generation failed (%s); using structured gap curriculum.", exc)
            ai_status = "ERROR_FALLBACK_CURRICULUM"
            roadmap_payload = _build_structured_curriculum_fallback(
                career, gap_report.weak_skills, gap_report.missing_skills, target_weeks, weekly_hours
            )
    else:
        roadmap_payload = _build_structured_curriculum_fallback(
            career, gap_report.weak_skills, gap_report.missing_skills, target_weeks, weekly_hours
        )

    now = utc_now_iso()
    progress = _recompute_progress(roadmap_payload["tasks"])
    roadmap_id = new_id()
    doc = {
        "id": roadmap_id,
        "user_id": user["id"],
        "career_id": career["id"],
        "career_title": career["title"],
        "weekly_hours": weekly_hours,
        "estimated_duration_weeks": roadmap_payload["estimated_duration_weeks"],
        "overview": roadmap_payload["overview"],
        "levels": roadmap_payload["levels"],
        "weekly_goals": roadmap_payload["weekly_goals"],
        "monthly_milestones": roadmap_payload["monthly_milestones"],
        "tasks": roadmap_payload["tasks"],
        "project_suggestions": roadmap_payload["project_suggestions"],
        "rag_sources": [
            {"title": d.get("title"), "source": d.get("source")} for d in rag_docs
        ],
        "ai_status": ai_status,
        **progress,
        "created_at": now,
        "updated_at": now,
    }
    await db["roadmaps"].insert_one(doc)
    await db["progress_tracking"].insert_one(
        {
            "id": new_id(),
            "user_id": user["id"],
            "roadmap_id": roadmap_id,
            **progress,
            "updated_at": now,
        }
    )
    return doc


async def update_roadmap_task_progress(
    db: Any,
    user: Dict[str, Any],
    roadmap_id: str,
    task_id: str,
    new_status: str,
) -> Dict[str, Any]:
    roadmap = await db["roadmaps"].find_one({"id": roadmap_id})
    if not roadmap:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found.")
    if roadmap["user_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this roadmap.")

    tasks = list(roadmap.get("tasks") or [])
    found = False
    for t in tasks:
        if t.get("task_id") == task_id:
            t["status"] = new_status
            found = True
            break
    if not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap task not found.")

    progress = _recompute_progress(tasks)
    now = utc_now_iso()
    await db["roadmaps"].update_one(
        {"id": roadmap_id},
        {"$set": {"tasks": tasks, **progress, "updated_at": now}},
    )
    await db["progress_tracking"].update_one(
        {"roadmap_id": roadmap_id, "user_id": roadmap["user_id"]},
        {"$set": {**progress, "updated_at": now}},
        upsert=True,
    )
    updated = await db["roadmaps"].find_one({"id": roadmap_id}, {"_id": 0})
    return updated
