from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.security import decode_token
from app.db import mongo

bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str = "Not authenticated") -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"})


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db=Depends(mongo.get_db),
) -> dict:
    """User identity always comes from the verified token, never from the request body."""
    if creds is None:
        raise _unauthorized()
    try:
        payload = decode_token(creds.credentials, "access")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
    except (ValueError, InvalidId, KeyError):
        raise _unauthorized("Invalid or expired token")
    if user is None:
        raise _unauthorized("User no longer exists")
    return user


async def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin access required")
    return user
