"""Async MongoDB-compatible in-memory store strictly for automated Pytest suites."""

from copy import deepcopy
from dataclasses import dataclass
import re
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class InsertOneResult:
    inserted_id: Any


@dataclass
class InsertManyResult:
    inserted_ids: List[Any]


@dataclass
class UpdateResult:
    matched_count: int
    modified_count: int


@dataclass
class DeleteResult:
    deleted_count: int


def _get_nested(doc: Dict[str, Any], key: str) -> Any:
    cur: Any = doc
    for part in key.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _matches_filter(doc: Dict[str, Any], filt: Optional[Dict[str, Any]]) -> bool:
    if not filt:
        return True
    for k, v in filt.items():
        if k == "$or":
            if not any(_matches_filter(doc, sub) for sub in v):
                return False
            continue
        if k == "$and":
            if not all(_matches_filter(doc, sub) for sub in v):
                return False
            continue
        val = _get_nested(doc, k)
        if isinstance(v, dict):
            for op, target in v.items():
                if op == "$in":
                    if isinstance(val, list):
                        if not any(item in target for item in val):
                            return False
                    elif val not in target:
                        return False
                elif op == "$nin":
                    if val in target:
                        return False
                elif op == "$ne":
                    if val == target:
                        return False
                elif op == "$gte":
                    if val is None or val < target:
                        return False
                elif op == "$gt":
                    if val is None or val <= target:
                        return False
                elif op == "$lte":
                    if val is None or val > target:
                        return False
                elif op == "$lt":
                    if val is None or val >= target:
                        return False
                elif op == "$regex":
                    flags = re.IGNORECASE if v.get("$options") == "i" else 0
                    if val is None or not re.search(target, str(val), flags):
                        return False
                elif op == "$options":
                    continue
                else:
                    raise ValueError(f"Unsupported query operator: {op}")
        else:
            if isinstance(val, list) and not isinstance(v, list):
                if v not in val:
                    return False
            elif val != v:
                return False
    return True


def _apply_update(doc: Dict[str, Any], update: Dict[str, Any]) -> bool:
    modified = False
    if "$set" in update:
        for k, v in update["$set"].items():
            doc[k] = deepcopy(v)
            modified = True
    if "$inc" in update:
        for k, v in update["$inc"].items():
            doc[k] = (doc.get(k) or 0) + v
            modified = True
    if "$push" in update:
        for k, v in update["$push"].items():
            arr = doc.setdefault(k, [])
            arr.append(deepcopy(v))
            modified = True
    return modified


class InMemoryCursor:
    def __init__(self, docs: List[Dict[str, Any]]) -> None:
        self._docs = docs
        self._sort_spec: List[Tuple[str, int]] = []
        self._skip = 0
        self._limit: Optional[int] = None

    def sort(self, key_or_list: Any, direction: int = 1) -> "InMemoryCursor":
        if isinstance(key_or_list, list):
            self._sort_spec = list(key_or_list)
        else:
            self._sort_spec = [(key_or_list, direction)]
        return self

    def skip(self, count: int) -> "InMemoryCursor":
        self._skip = count
        return self

    def limit(self, count: int) -> "InMemoryCursor":
        self._limit = count
        return self

    async def to_list(self, length: Optional[int] = None) -> List[Dict[str, Any]]:
        results = [deepcopy(d) for d in self._docs]
        for field, direction in reversed(self._sort_spec):
            results.sort(
                key=lambda d: (d.get(field) is None, d.get(field) or ""),
                reverse=(direction < 0),
            )
        if self._skip:
            results = results[self._skip :]
        cap = self._limit if self._limit is not None else length
        if cap is not None:
            results = results[:cap]
        return results


class InMemoryCollection:
    def __init__(self, name: str) -> None:
        self.name = name
        self._docs: List[Dict[str, Any]] = []
        self._unique_fields: List[str] = []

    async def create_index(self, keys: List[Tuple[str, int]], unique: bool = False) -> str:
        name = "_".join(f"{k}_{d}" for k, d in keys)
        if unique and len(keys) == 1:
            field = keys[0][0]
            if field not in self._unique_fields:
                self._unique_fields.append(field)
        return name

    async def find_one(
        self, filt: Optional[Dict[str, Any]] = None, projection: Optional[Dict[str, int]] = None
    ) -> Optional[Dict[str, Any]]:
        for doc in self._docs:
            if _matches_filter(doc, filt):
                res = deepcopy(doc)
                if projection and projection.get("_id") == 0:
                    res.pop("_id", None)
                return res
        return None

    def find(
        self, filt: Optional[Dict[str, Any]] = None, projection: Optional[Dict[str, int]] = None
    ) -> InMemoryCursor:
        matched = []
        for doc in self._docs:
            if _matches_filter(doc, filt):
                item = deepcopy(doc)
                if projection and projection.get("_id") == 0:
                    item.pop("_id", None)
                matched.append(item)
        return InMemoryCursor(matched)

    async def insert_one(self, doc: Dict[str, Any]) -> InsertOneResult:
        copy = deepcopy(doc)
        for uf in self._unique_fields:
            val = copy.get(uf)
            if val is not None and any(d.get(uf) == val for d in self._docs):
                raise ValueError(f"Duplicate key error on unique field '{uf}': {val}")
        copy.setdefault("_id", copy.get("id", str(len(self._docs) + 1)))
        self._docs.append(copy)
        return InsertOneResult(inserted_id=copy["_id"])

    async def insert_many(self, docs: List[Dict[str, Any]]) -> InsertManyResult:
        ids = []
        for doc in docs:
            res = await self.insert_one(doc)
            ids.append(res.inserted_id)
        return InsertManyResult(inserted_ids=ids)

    async def update_one(
        self, filt: Dict[str, Any], update: Dict[str, Any], upsert: bool = False
    ) -> UpdateResult:
        for doc in self._docs:
            if _matches_filter(doc, filt):
                modified = _apply_update(doc, update)
                return UpdateResult(matched_count=1, modified_count=1 if modified else 0)
        if upsert:
            new_doc = deepcopy(filt)
            _apply_update(new_doc, update)
            await self.insert_one(new_doc)
            return UpdateResult(matched_count=0, modified_count=1)
        return UpdateResult(matched_count=0, modified_count=0)

    async def delete_one(self, filt: Dict[str, Any]) -> DeleteResult:
        for i, doc in enumerate(self._docs):
            if _matches_filter(doc, filt):
                self._docs.pop(i)
                return DeleteResult(deleted_count=1)
        return DeleteResult(deleted_count=0)

    async def delete_many(self, filt: Dict[str, Any]) -> DeleteResult:
        before = len(self._docs)
        self._docs = [d for d in self._docs if not _matches_filter(d, filt)]
        return DeleteResult(deleted_count=before - len(self._docs))

    async def count_documents(self, filt: Optional[Dict[str, Any]] = None) -> int:
        if not filt:
            return len(self._docs)
        return sum(1 for d in self._docs if _matches_filter(d, filt))


class InMemoryDatabase:
    """Collection registry mimicking AsyncIOMotorDatabase for Pytest."""

    def __init__(self) -> None:
        self._collections: Dict[str, InMemoryCollection] = {}

    def __getitem__(self, name: str) -> InMemoryCollection:
        if name not in self._collections:
            self._collections[name] = InMemoryCollection(name)
        return self._collections[name]

    async def list_collection_names(self) -> List[str]:
        return list(self._collections.keys())
