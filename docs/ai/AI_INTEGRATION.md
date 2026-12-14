# Google Gemini API Integration

## Configuration
- SDK: Official `google-genai` Python SDK (`backend/app/ai/gemini_service.py`).
- Environment variables:
  - `GEMINI_API_KEY`: Google AI Studio / Gemini API key (never exposed to frontend JS).
  - `GEMINI_MODEL`: Primary generation model (default `gemini-2.5-flash`).
  - `GEMINI_EMBEDDING_MODEL`: Embedding model (default `text-embedding-004`).

## Implemented AI Functions
1. `explain_skill_gap` -> `SkillGapAIExplanation`
2. `explain_career_recommendation` -> `CareerAIExplanation`
3. `generate_personalized_roadmap` -> `GeneratedRoadmapPayload`
4. `generate_learning_suggestions` -> `LearningSuggestionsPayload`
5. `analyze_student_performance` -> `StudentPerformanceAnalysisPayload`

## Guardrails & Reliability
- **Timeouts & Retries:** `asyncio.wait_for` timeout (`30s` default) + up to 3 attempts with exponential backoff on rate limits (`429` / `RESOURCE_EXHAUSTED`).
- **Structured Output Validation:** `response_mime_type="application/json"` + `response_schema` + strict Pydantic v2 validation (`model_validate`).
- **Score Integrity:** Backend computes all assessment, gap, and compatibility numbers; Gemini receives them read-only.
- **Usage Logging:** Prompt/completion/total tokens and errors are logged to `ai_usage_logs`.
- **Unconfigured Behavior:** `/api/ai/*` returns HTTP `503 Service Unavailable` with `NOT CONFIGURED` message if `GEMINI_API_KEY` is missing.
