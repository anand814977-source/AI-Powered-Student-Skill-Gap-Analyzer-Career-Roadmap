from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import get_settings

_client: AsyncIOMotorClient | None = None


def connect() -> None:
    global _client
    s = get_settings()
    _client = AsyncIOMotorClient(s.mongodb_uri, serverSelectionTimeoutMS=3000)


def close() -> None:
    if _client:
        _client.close()


def get_db() -> AsyncIOMotorDatabase:
    assert _client is not None, "Database not connected"
    return _client[get_settings().mongodb_db]
