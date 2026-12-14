"""MongoDB Atlas async connection management using Motor."""

import logging
from typing import Any, Optional

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import get_settings

logger = logging.getLogger("skillgap.database")


class DatabaseManager:
    """Holds the singleton Motor client and database reference."""

    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    connected: bool = False
    last_error: Optional[str] = None

    async def connect(self) -> None:
        settings = get_settings()
        if not settings.is_mongodb_configured:
            self.client = None
            self.db = None
            self.connected = False
            self.last_error = "MONGODB_URI is not configured in .env."
            logger.warning("MongoDB Atlas is NOT CONFIGURED (%s).", self.last_error)
            return

        try:
            self.client = AsyncIOMotorClient(
                settings.MONGODB_URI,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
            )
            await self.client.admin.command("ping")
            self.db = self.client[settings.DATABASE_NAME]
            self.connected = True
            self.last_error = None
            logger.info("Connected to MongoDB database '%s'.", settings.DATABASE_NAME)
        except Exception as exc:
            self.connected = False
            self.last_error = str(exc)
            logger.error("Failed to connect to MongoDB Atlas: %s", exc)

    async def close(self) -> None:
        if self.client is not None:
            self.client.close()
        self.client = None
        self.db = None
        self.connected = False

    async def ping(self) -> dict[str, Any]:
        settings = get_settings()
        if not settings.is_mongodb_configured:
            return {
                "status": "NOT_CONFIGURED",
                "configured": False,
                "connected": False,
                "detail": "Set MONGODB_URI in .env to connect to MongoDB Atlas.",
            }
        if self.client is None or self.db is None:
            await self.connect()
        if self.client is None or not self.connected:
            return {
                "status": "ERROR",
                "configured": True,
                "connected": False,
                "detail": self.last_error or "Unable to reach MongoDB Atlas.",
            }
        try:
            await self.client.admin.command("ping")
            return {
                "status": "CONNECTED",
                "configured": True,
                "connected": True,
                "database": settings.DATABASE_NAME,
            }
        except Exception as exc:
            self.connected = False
            self.last_error = str(exc)
            return {
                "status": "ERROR",
                "configured": True,
                "connected": False,
                "detail": str(exc),
            }


db_manager = DatabaseManager()


async def get_database() -> Any:
    """FastAPI dependency returning the active database handle."""
    settings = get_settings()
    if db_manager.db is None:
        if settings.is_mongodb_configured:
            await db_manager.connect()
    if db_manager.db is None or not db_manager.connected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Database is not configured or unreachable. "
                "Please set a valid MONGODB_URI in .env and ensure MongoDB Atlas is accessible."
            ),
        )
    return db_manager.db
