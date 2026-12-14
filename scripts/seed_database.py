"""Idempotent database seed script for careers, skills, MCQ questions, resources, RAG docs, and Admin user."""

import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.connection import db_manager
from app.database.indexes import ensure_indexes
from app.database.seed_data import SEED_CAREERS, SEED_QUESTIONS, SEED_RESOURCES, SEED_SKILLS
from app.rag.rag_service import rag_service
from app.utils.helpers import new_id, utc_now_iso


async def seed_all(db, settings) -> None:
    now = utc_now_iso()

    for skill in SEED_SKILLS:
        doc = {**skill, "is_seed": True, "updated_at": now}
        await db["skills"].update_one({"id": doc["id"]}, {"$set": doc}, upsert=True)

    for career in SEED_CAREERS:
        doc = {**career, "is_seed": True, "updated_at": now}
        await db["career_roles"].update_one({"id": doc["id"]}, {"$set": doc}, upsert=True)

    for q in SEED_QUESTIONS:
        doc = {**q, "is_seed": True, "updated_at": now}
        await db["questions"].update_one({"id": doc["id"]}, {"$set": doc}, upsert=True)

    for res in SEED_RESOURCES:
        doc = {**res, "is_seed": True, "updated_at": now}
        await db["learning_resources"].update_one({"id": doc["id"]}, {"$set": doc}, upsert=True)

    # Seed Admin account from environment config (never hardcode real secrets)
    admin_email = settings.ADMIN_EMAIL.strip().lower()
    existing_admin = await db["users"].find_one({"email": admin_email})
    if not existing_admin:
        await db["users"].insert_one(
            {
                "id": new_id(),
                "full_name": settings.ADMIN_NAME,
                "email": admin_email,
                "password_hash": hash_password(settings.ADMIN_PASSWORD),
                "role": "admin",
                "college_name": "Platform Administration",
                "branch": "Administration",
                "academic_year": "Staff",
                "technical_skills": {},
                "verified_assessment_scores": {},
                "career_interests": [],
                "target_career_id": None,
                "bio": "Default administrator account created by seed script.",
                "is_active": True,
                "is_seed": True,
                "created_at": now,
                "updated_at": now,
            }
        )
        print(f"Seeded admin user: {admin_email}")
    else:
        print(f"Admin user already exists: {admin_email}")

    # Ingest RAG knowledge base chunks (generates Gemini embeddings when GEMINI_API_KEY is set)
    kb_result = await rag_service.ingest_knowledge_base(db, ROOT_DIR / "knowledge_base")
    print(f"RAG knowledge base ingestion: {kb_result}")


async def main() -> None:
    settings = get_settings()
    if not settings.is_mongodb_configured:
        print("[NOT CONFIGURED] MONGODB_URI is not set in .env. Please configure MongoDB Atlas first.")
        sys.exit(1)

    await db_manager.connect()
    if not db_manager.connected or db_manager.db is None:
        print(f"[ERROR] Could not connect to MongoDB Atlas: {db_manager.last_error}")
        sys.exit(1)

    await ensure_indexes(db_manager.db)
    await seed_all(db_manager.db, settings)
    print("Database seeding completed successfully.")
    await db_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
