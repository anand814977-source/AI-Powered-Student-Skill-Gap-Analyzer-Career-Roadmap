"""Deterministic skill profile aggregation and assessment scoring service."""

from typing import Any, Dict, List
from fastapi import HTTPException, status

from app.schemas.assessment import (
    AssessmentResultOut,
    AssessmentSubmissionRequest,
    DifficultyBreakdown,
    QuestionReviewItem,
)
from app.utils.helpers import new_id, utc_now_iso


# Mapping from assessment category names to canonical skill names
CATEGORY_TO_SKILL = {
    "Python": "Python",
    "Java": "Java",
    "C++": "C++",
    "JavaScript": "JavaScript",
    "HTML/CSS": "HTML/CSS",
    "Database Management": "Database Management",
    "SQL": "SQL",
    "Web Development": "Web Development",
    "Artificial Intelligence": "Artificial Intelligence",
    "Machine Learning": "Machine Learning",
    "Data Structures": "Data Structures",
    "Problem Solving": "Problem Solving",
    "Communication Skills": "Communication Skills",
}


async def evaluate_and_save_assessment(
    db: Any,
    user: Dict[str, Any],
    payload: AssessmentSubmissionRequest,
) -> AssessmentResultOut:
    """Evaluate submitted MCQ answers strictly against stored question answer keys."""
    if not payload.answers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one answer must be submitted.",
        )

    question_ids = list(payload.answers.keys())
    questions = await db["questions"].find({"id": {"$in": question_ids}}).to_list(length=200)
    if not questions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No matching assessment questions found for submitted answers.",
        )

    question_map = {q["id"]: q for q in questions}
    total = len(questions)
    correct_count = 0
    diff_totals: Dict[str, Dict[str, int]] = {}
    reviews: List[QuestionReviewItem] = []

    for qid, q in question_map.items():
        selected = payload.answers.get(qid)
        correct_opt = int(q["correct_option"])
        is_correct = selected is not None and int(selected) == correct_opt
        if is_correct:
            correct_count += 1

        diff = q.get("difficulty", "beginner")
        bucket = diff_totals.setdefault(diff, {"total": 0, "correct": 0})
        bucket["total"] += 1
        if is_correct:
            bucket["correct"] += 1

        reviews.append(
            QuestionReviewItem(
                question_id=qid,
                prompt=q["prompt"],
                difficulty=diff,
                selected_option=selected,
                correct_option=correct_opt,
                is_correct=is_correct,
                explanation=q.get("explanation", ""),
            )
        )

    score_pct = round((correct_count / total) * 100.0, 2) if total > 0 else 0.0
    breakdown = {
        diff: DifficultyBreakdown(
            total=stats["total"],
            correct=stats["correct"],
            percentage=round((stats["correct"] / stats["total"]) * 100.0, 2) if stats["total"] else 0.0,
        )
        for diff, stats in diff_totals.items()
    }

    now = utc_now_iso()
    record = {
        "id": new_id(),
        "user_id": user["id"],
        "category": payload.category,
        "difficulty": payload.difficulty or "mixed",
        "total_questions": total,
        "correct_answers": correct_count,
        "score_percentage": score_pct,
        "time_taken_seconds": payload.time_taken_seconds,
        "difficulty_breakdown": {k: v.model_dump() for k, v in breakdown.items()},
        "question_reviews": [r.model_dump() for r in reviews],
        "answers": payload.answers,
        "created_at": now,
    }
    await db["assessments"].insert_one(record)

    # Update user's verified assessment score cache inside profile if category maps to a skill
    skill_name = CATEGORY_TO_SKILL.get(payload.category, payload.category)
    current_skills = dict(user.get("technical_skills") or {})
    # Blend or record verified score: take max or weighted update (70% verified assessment, 30% self-reported if present, else 100% assessment)
    if skill_name in current_skills:
        blended = round(0.7 * score_pct + 0.3 * float(current_skills[skill_name]))
    else:
        blended = round(score_pct)
    current_skills[skill_name] = int(max(0, min(100, blended)))

    verified_scores = dict(user.get("verified_assessment_scores") or {})
    verified_scores[payload.category] = score_pct

    await db["users"].update_one(
        {"id": user["id"]},
        {
            "$set": {
                "technical_skills": current_skills,
                "verified_assessment_scores": verified_scores,
                "updated_at": now,
            }
        },
    )

    return AssessmentResultOut(
        id=record["id"],
        user_id=record["user_id"],
        category=record["category"],
        difficulty=record["difficulty"],
        total_questions=total,
        correct_answers=correct_count,
        score_percentage=score_pct,
        time_taken_seconds=payload.time_taken_seconds,
        difficulty_breakdown=breakdown,
        question_reviews=reviews,
        created_at=now,
    )


async def get_student_effective_skills(db: Any, user: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Build canonical skill levels from verified assessments (priority) and self-reported profile."""
    skills: Dict[str, Dict[str, Any]] = {}
    profile_skills = user.get("technical_skills") or {}
    for name, val in profile_skills.items():
        skills[name.lower()] = {
            "name": name,
            "level": float(val),
            "source": "profile",
        }

    # Latest verified assessment per category overrides or upgrades source attribution
    assessments = (
        await db["assessments"]
        .find({"user_id": user["id"]})
        .sort("created_at", -1)
        .to_list(length=200)
    )
    seen_cats: set[str] = set()
    for a in assessments:
        cat = a.get("category")
        if not cat or cat in seen_cats:
            continue
        seen_cats.add(cat)
        canonical = CATEGORY_TO_SKILL.get(cat, cat)
        score = float(a.get("score_percentage", 0.0))
        key = canonical.lower()
        if key in skills:
            # Keep verified assessment weight high while acknowledging profile
            skills[key] = {
                "name": canonical,
                "level": round(score, 2),
                "source": "verified_assessment",
            }
        else:
            skills[key] = {
                "name": canonical,
                "level": round(score, 2),
                "source": "verified_assessment",
            }
    return skills
