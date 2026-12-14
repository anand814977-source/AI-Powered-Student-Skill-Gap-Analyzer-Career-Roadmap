# Retrieval-Augmented Generation (RAG) Architecture

## Knowledge Base (`knowledge_base/`)
- `knowledge_base/careers/`: AI/ML Engineer, Full Stack Developer, Data Scientist & Data Analyst guides.
- `knowledge_base/skills/`: Python, Cloud & Cybersecurity engineering foundations.
- `knowledge_base/resources/`: Curated official courses, docs, and security references.

## Ingestion & Retrieval Pipeline (`backend/app/rag/rag_service.py`)
1. **Chunking:** Markdown documents are split into overlapping 700-character chunks (`overlap=120`).
2. **Embedding:** When `GEMINI_API_KEY` is configured, each chunk is embedded with `text-embedding-004` (`768` dimensions) and stored in MongoDB `rag_documents`.
3. **Retrieval Modes:**
   - **Mode 1 (`ATLAS_VECTOR_SEARCH`):** Executes MongoDB Atlas `$vectorSearch` pipeline against `rag_vector_index`.
   - **Mode 2 (`EMBEDDING_COSINE_SIMILARITY`):** Computes cosine similarity across stored `rag_documents` vectors if Atlas Vector Search index is unavailable locally.
   - **Mode 3 (`LEXICAL_FALLBACK`):** Keyword-overlap retrieval when `GEMINI_API_KEY` is not yet configured.
4. **Grounded Generation:** Retrieved chunks and source titles are injected into Gemini prompts and returned in `rag_sources` on Skill Gap and Roadmap responses.
