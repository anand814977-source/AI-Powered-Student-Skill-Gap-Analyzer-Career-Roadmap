"""Retrieval-Augmented Generation (RAG) service using Gemini Embeddings and MongoDB Vector Search."""

import logging
import math
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.ai.gemini_service import GeminiNotConfiguredError, GeminiService, gemini_service
from app.utils.helpers import new_id, utc_now_iso

logger = logging.getLogger("skillgap.rag")


def chunk_text(text: str, chunk_size: int = 700, overlap: int = 120) -> List[str]:
    """Split markdown/text knowledge documents into overlapping chunks."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    chunks: List[str] = []
    start = 0
    while start < len(cleaned):
        end = start + chunk_size
        chunks.append(cleaned[start:end])
        if end >= len(cleaned):
            break
        start = max(0, end - overlap)
    return chunks


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class RAGService:
    """Ingests knowledge base documents, generates Gemini embeddings, and retrieves relevant context."""

    def __init__(self, ai_service: Optional[GeminiService] = None) -> None:
        self.ai_service = ai_service or gemini_service

    async def ingest_knowledge_base(self, db: Any, kb_root: Path) -> Dict[str, Any]:
        """Chunk knowledge base files, generate Gemini embeddings if configured, and upsert into rag_documents."""
        if not kb_root.exists():
            return {"ingested_chunks": 0, "embeddings_generated": False, "detail": "Knowledge base folder missing."}

        files = sorted(kb_root.rglob("*.md"))
        ingested = 0
        embedded_count = 0
        embeddings_available = self.ai_service.is_configured()

        for file_path in files:
            rel_path = str(file_path.relative_to(kb_root)).replace("\\", "/")
            doc_type = rel_path.split("/")[0] if "/" in rel_path else "general"
            raw = file_path.read_text(encoding="utf-8")
            title = raw.splitlines()[0].lstrip("# ").strip() if raw.splitlines() else file_path.stem
            chunks = chunk_text(raw)

            for idx, content in enumerate(chunks):
                chunk_id = f"{rel_path}::chunk-{idx}"
                embedding: Optional[List[float]] = None
                if embeddings_available:
                    try:
                        embedding = await self.ai_service.generate_embedding(content)
                        embedded_count += 1
                    except Exception as exc:
                        logger.warning("Embedding skipped for %s: %s", chunk_id, exc)
                        embeddings_available = False

                existing = await db["rag_documents"].find_one({"chunk_key": chunk_id})
                doc_payload = {
                    "id": existing["id"] if existing else new_id(),
                    "chunk_key": chunk_id,
                    "title": title,
                    "doc_type": doc_type,
                    "source": rel_path,
                    "content": content,
                    "embedding": embedding,
                    "has_embedding": embedding is not None,
                    "is_seed": True,
                    "updated_at": utc_now_iso(),
                }
                if existing:
                    await db["rag_documents"].update_one({"id": existing["id"]}, {"$set": doc_payload})
                else:
                    doc_payload["created_at"] = utc_now_iso()
                    await db["rag_documents"].insert_one(doc_payload)
                ingested += 1

        return {
            "files_processed": len(files),
            "ingested_chunks": ingested,
            "embedded_chunks": embedded_count,
            "embeddings_generated": embedded_count > 0,
        }

    async def retrieve_relevant_documents(
        self,
        db: Any,
        query: str,
        top_k: int = 4,
    ) -> Dict[str, Any]:
        """Retrieve relevant documents via MongoDB Atlas $vectorSearch, cosine similarity, or keyword fallback."""
        docs = await db["rag_documents"].find({}).to_list(length=500)
        if not docs:
            return {"mode": "EMPTY_KNOWLEDGE_BASE", "documents": []}

        # 1. Try MongoDB Atlas $vectorSearch when Gemini embeddings + Motor aggregate are available
        query_embedding: Optional[List[float]] = None
        if self.ai_service.is_configured():
            try:
                query_embedding = await self.ai_service.generate_embedding(query)
            except (GeminiNotConfiguredError, Exception) as exc:
                logger.warning("Query embedding failed, falling back to lexical retrieval: %s", exc)

        if query_embedding is not None and hasattr(db["rag_documents"], "aggregate"):
            try:
                pipeline = [
                    {
                        "$vectorSearch": {
                            "index": "rag_vector_index",
                            "path": "embedding",
                            "queryVector": query_embedding,
                            "numCandidates": 40,
                            "limit": top_k,
                        }
                    },
                    {
                        "$project": {
                            "_id": 0,
                            "id": 1,
                            "title": 1,
                            "doc_type": 1,
                            "source": 1,
                            "content": 1,
                            "score": {"$meta": "vectorSearchScore"},
                        }
                    },
                ]
                atlas_results = await db["rag_documents"].aggregate(pipeline).to_list(length=top_k)
                if atlas_results:
                    return {"mode": "ATLAS_VECTOR_SEARCH", "documents": atlas_results}
            except Exception as exc:
                logger.info("Atlas $vectorSearch unavailable (%s); trying in-app vector/lexical scoring.", exc)

        # 2. Cosine similarity over stored document embeddings
        if query_embedding is not None:
            scored_vectors = []
            for d in docs:
                emb = d.get("embedding")
                if emb:
                    sim = cosine_similarity(query_embedding, emb)
                    scored_vectors.append((sim, d))
            if scored_vectors:
                scored_vectors.sort(key=lambda item: item[0], reverse=True)
                top = [
                    {
                        "id": d.get("id"),
                        "title": d.get("title"),
                        "doc_type": d.get("doc_type"),
                        "source": d.get("source"),
                        "content": d.get("content"),
                        "score": round(score, 4),
                    }
                    for score, d in scored_vectors[:top_k]
                ]
                return {"mode": "EMBEDDING_COSINE_SIMILARITY", "documents": top}

        # 3. Deterministic keyword overlap retrieval (clearly labeled)
        query_terms = {w.lower().strip(",.?!:;()[]{}") for w in query.split() if len(w) > 2}
        scored_lexical = []
        for d in docs:
            haystack = f"{d.get('title', '')} {d.get('source', '')} {d.get('content', '')}".lower()
            hits = sum(1 for term in query_terms if term in haystack)
            if hits > 0:
                scored_lexical.append((hits, d))
        scored_lexical.sort(key=lambda item: item[0], reverse=True)
        selected = [d for _, d in scored_lexical[:top_k]] if scored_lexical else docs[:top_k]
        return {
            "mode": "LEXICAL_FALLBACK",
            "documents": [
                {
                    "id": d.get("id"),
                    "title": d.get("title"),
                    "doc_type": d.get("doc_type"),
                    "source": d.get("source"),
                    "content": d.get("content"),
                    "score": None,
                }
                for d in selected
            ],
        }


rag_service = RAGService()
