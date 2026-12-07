from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from app.core.deps import get_current_user
from app.db import mongo
from app.models.student import ProfileUpdate
from app.routers.auth import public_user

router = APIRouter(prefix="/api/student", tags=["student"])


@router.get("/profile")
async def get_profile(user: dict = Depends(get_current_user)):
    return public_user(user)


@router.put("/profile")
async def update_profile(body: ProfileUpdate, user: dict = Depends(get_current_user), db=Depends(mongo.get_db)):
    changes = body.model_dump(exclude_unset=True)
    if changes:
        changes["updated_at"] = datetime.now(timezone.utc)
        await db.users.update_one({"_id": user["_id"]}, {"$set": changes})
    return public_user(await db.users.find_one({"_id": user["_id"]}))
