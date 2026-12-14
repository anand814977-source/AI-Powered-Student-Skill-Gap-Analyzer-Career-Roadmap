"""Pytest fixtures providing isolated async in-memory DB seeded with test catalog."""

from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.core.rate_limit import ai_rate_limiter, auth_rate_limiter
from app.core.security import _REVOKED_TOKENS, hash_password
from app.database.connection import get_database
from app.database.indexes import ensure_indexes
from app.database.memory_store import InMemoryDatabase
from app.database.seed_data import SEED_CAREERS, SEED_QUESTIONS, SEED_RESOURCES, SEED_SKILLS
from app.main import app
from app.rag.rag_service import rag_service
from app.utils.helpers import new_id, utc_now_iso


async def _seed_test_db(db: InMemoryDatabase) -> None:
    now = utc_now_iso()
    await ensure_indexes(db)
    for skill in SEED_SKILLS:
        await db["skills"].insert_one({**skill, "is_seed": True, "updated_at": now})
    for career in SEED_CAREERS:
        await db["career_roles"].insert_one({**career, "is_seed": True, "updated_at": now})
    for q in SEED_QUESTIONS:
        await db["questions"].insert_one({**q, "is_seed": True, "updated_at": now})
    for res in SEED_RESOURCES:
        await db["learning_resources"].insert_one({**res, "is_seed": True, "updated_at": now})

    settings = get_settings()
    await db["users"].insert_one(
        {
            "id": new_id(),
            "full_name": "Test Admin",
            "email": settings.ADMIN_EMAIL.lower(),
            "password_hash": hash_password(settings.ADMIN_PASSWORD),
            "role": "admin",
            "college_name": "Admin",
            "branch": "Admin",
            "academic_year": "Staff",
            "technical_skills": {},
            "verified_assessment_scores": {},
            "career_interests": [],
            "target_career_id": None,
            "bio": "",
            "is_active": True,
            "is_seed": True,
            "created_at": now,
            "updated_at": now,
        }
    )
    kb_dir = BACKEND_DIR.parent / "knowledge_base"
    await rag_service.ingest_knowledge_base(db, kb_dir)


@pytest.fixture()
def test_db():
    import asyncio

    db = InMemoryDatabase()
    asyncio.run(_seed_test_db(db))
    return db


@pytest.fixture()
def client(test_db: InMemoryDatabase):
    auth_rate_limiter.reset()
    ai_rate_limiter.reset()
    _REVOKED_TOKENS.clear()

    async def _override_db():
        return test_db

    app.dependency_overrides[get_database] = _override_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
