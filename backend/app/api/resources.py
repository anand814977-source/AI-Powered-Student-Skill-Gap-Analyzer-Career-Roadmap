"""Learning resources endpoints."""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database.connection import get_database

router = APIRouter(prefix="/api/resources", tags=["Learning Resources"])


@router.get("")
async def list_resources(
    category: Optional[str] = Query(default=None),
    level: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    filt: Dict[str, Any] = {}
    if category:
        filt["category"] = category
    if level:
        filt["level"] = level
    if search:
        filt["title"] = {"$regex": search, "$options": "i"}

    items = await db["learning_resources"].find(filt, {"_id": 0}).to_list(length=limit)
    return {"count": len(items), "resources": items}


@router.get("/{resource_id}")
async def get_resource(
    resource_id: str,
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    item = await db["learning_resources"].find_one({"id": resource_id}, {"_id": 0})
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning resource not found.")
    return item
