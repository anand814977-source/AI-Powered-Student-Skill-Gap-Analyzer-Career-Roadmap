from motor.motor_asyncio import AsyncIOMotorDatabase


async def create_indexes(db: AsyncIOMotorDatabase) -> None:
    await db.users.create_index("email", unique=True)
    for name in ("assessments", "skill_gap_reports", "career_recommendations", "roadmaps"):
        await db[name].create_index([("user_id", 1), ("created_at", -1)])
    await db.progress_tracking.create_index([("user_id", 1), ("roadmap_id", 1)])
