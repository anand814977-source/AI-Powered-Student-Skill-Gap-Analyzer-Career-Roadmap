"""MongoDB collection schema definitions and index creation."""

import logging
from typing import Any

from pymongo import ASCENDING, DESCENDING

logger = logging.getLogger("skillgap.indexes")

COLLECTIONS = [
    "users",
    "assessments",
    "questions",
    "skills",
    "career_roles",
    "skill_gap_reports",
    "career_recommendations",
    "roadmaps",
    "learning_resources",
    "progress_tracking",
    "rag_documents",
    "ai_usage_logs",
]


async def ensure_indexes(db: Any) -> dict[str, list[str]]:
    """Create indexes across all 12 MongoDB collections idempotently."""
    created: dict[str, list[str]] = {}

    created["users"] = [
        await db["users"].create_index([("id", ASCENDING)], unique=True),
        await db["users"].create_index([("email", ASCENDING)], unique=True),
        await db["users"].create_index([("role", ASCENDING)]),
    ]
    created["assessments"] = [
        await db["assessments"].create_index([("id", ASCENDING)], unique=True),
        await db["assessments"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)]),
        await db["assessments"].create_index([("category", ASCENDING)]),
    ]
    created["questions"] = [
        await db["questions"].create_index([("id", ASCENDING)], unique=True),
        await db["questions"].create_index([("category", ASCENDING), ("difficulty", ASCENDING)]),
    ]
    created["skills"] = [
        await db["skills"].create_index([("id", ASCENDING)], unique=True),
        await db["skills"].create_index([("name", ASCENDING)], unique=True),
    ]
    created["career_roles"] = [
        await db["career_roles"].create_index([("id", ASCENDING)], unique=True),
        await db["career_roles"].create_index([("slug", ASCENDING)], unique=True),
    ]
    created["skill_gap_reports"] = [
        await db["skill_gap_reports"].create_index([("id", ASCENDING)], unique=True),
        await db["skill_gap_reports"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)]),
    ]
    created["career_recommendations"] = [
        await db["career_recommendations"].create_index([("id", ASCENDING)], unique=True),
        await db["career_recommendations"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)]),
    ]
    created["roadmaps"] = [
        await db["roadmaps"].create_index([("id", ASCENDING)], unique=True),
        await db["roadmaps"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)]),
    ]
    created["learning_resources"] = [
        await db["learning_resources"].create_index([("id", ASCENDING)], unique=True),
        await db["learning_resources"].create_index([("category", ASCENDING)]),
    ]
    created["progress_tracking"] = [
        await db["progress_tracking"].create_index([("id", ASCENDING)], unique=True),
        await db["progress_tracking"].create_index([("user_id", ASCENDING), ("roadmap_id", ASCENDING)]),
    ]
    created["rag_documents"] = [
        await db["rag_documents"].create_index([("id", ASCENDING)], unique=True),
        await db["rag_documents"].create_index([("doc_type", ASCENDING)]),
    ]
    created["ai_usage_logs"] = [
        await db["ai_usage_logs"].create_index([("id", ASCENDING)], unique=True),
        await db["ai_usage_logs"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)]),
        await db["ai_usage_logs"].create_index([("feature", ASCENDING)]),
    ]
    logger.info("Ensured indexes across %d collections.", len(created))
    return created
