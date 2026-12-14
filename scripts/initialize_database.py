"""Initialize MongoDB Atlas collections and indexes for SkillGap AI."""

import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.database.connection import db_manager
from app.database.indexes import COLLECTIONS, ensure_indexes


async def main() -> None:
    settings = get_settings()
    if not settings.is_mongodb_configured:
        print("[NOT CONFIGURED] MONGODB_URI is not set in .env. Please configure MongoDB Atlas first.")
        sys.exit(1)

    await db_manager.connect()
    if not db_manager.connected or db_manager.db is None:
        print(f"[ERROR] Could not connect to MongoDB Atlas: {db_manager.last_error}")
        sys.exit(1)

    existing = await db_manager.db.list_collection_names()
    for name in COLLECTIONS:
        if name not in existing:
            await db_manager.db.create_collection(name)
            print(f"Created collection: {name}")

    indexes = await ensure_indexes(db_manager.db)
    print(f"Verified indexes across {len(indexes)} collections.")
    await db_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
