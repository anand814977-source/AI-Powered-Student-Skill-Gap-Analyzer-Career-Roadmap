"""Shared utility functions."""

from datetime import datetime, timezone
import uuid
from typing import Any, Dict


def new_id() -> str:
    return str(uuid.uuid4())


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def strip_mongo_id(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Return a shallow copy without MongoDB internal _id."""
    cleaned = dict(doc)
    cleaned.pop("_id", None)
    return cleaned
