# AI Usage & Engineering Log

## Runtime AI Telemetry Collection (`ai_usage_logs`)
The backend persists every Google Gemini API invocation, n8n webhook dispatch, and OpenClaw workflow execution in the `ai_usage_logs` MongoDB collection with:
- `id`, `user_id`, `feature` (`skill_gap_explanation`, `career_explanation`, `roadmap_generation`, `learning_suggestions`, `student_performance_analysis`, `n8n:*`, `openclaw_workflow`)
- `provider` (`google-gemini`, `n8n`, `openclaw`)
- `model`, `status` (`SUCCESS`, `FAILED`, `NOT_CONFIGURED`)
- `prompt_tokens`, `completion_tokens`, `total_tokens`, `error_message`, `created_at`

## Design Principles Enforced
1. **Zero Score Fabrication:** All assessment marks, skill gap percentages, and career compatibility scores are computed deterministically in Python backend services. Gemini only receives pre-computed verified numbers for explanation and roadmap planning.
2. **Strict Output Validation:** Every Gemini JSON payload is validated against Pydantic v2 schemas in `backend/app/ai/schemas.py`.
3. **Honest Availability Reporting:** When `GEMINI_API_KEY`, `MONGODB_URI`, `N8N_WEBHOOK_URL`, or OpenClaw are not configured, endpoints and health checks explicitly report `NOT_CONFIGURED` rather than returning simulated success.
