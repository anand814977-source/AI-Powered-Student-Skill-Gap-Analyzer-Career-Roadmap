# REST API Documentation

Interactive OpenAPI Swagger UI is available at `GET /docs` and ReDoc at `GET /redoc`.

## Health & Status
- `GET /health` — Reports database connectivity and configuration state of Gemini, n8n, and OpenClaw.
- `GET /api/ai/status` — Detailed runtime integration readiness.

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Register a student account (returns JWT + public profile).
- `POST /api/auth/login` — Authenticate student or admin (returns JWT).
- `POST /api/auth/logout` — Revoke current JWT.
- `GET /api/auth/me` — Return authenticated user profile.

## Student (`/api/student`)
- `GET /api/student/profile` — Get own student profile.
- `PUT /api/student/profile` — Update education, bio, technical skills, and interests.
- `GET /api/student/dashboard` — Aggregated live metrics, charts, recommendations, and recent assessments.

## Assessments (`/api/assessments`)
- `GET /api/assessments` — List categories and questions (strips answer keys).
- `POST /api/assessments/submit` — Grade submitted MCQ answers server-side and persist result.
- `GET /api/assessments/history` — List student's own assessment history.
- `GET /api/assessments/{id}` — Retrieve detailed question-by-question breakdown (owner or admin only).

## Skill Gap (`/api/skill-gap`)
- `POST /api/skill-gap/analyze` — Compute deterministic gap metrics + RAG retrieval + Gemini explanation.
- `GET /api/skill-gap/report` — Retrieve latest and historical gap reports.

## Careers (`/api/careers`)
- `GET /api/careers` — List all career roles.
- `GET /api/careers/{id}` — Get career details by id or slug.
- `POST /api/careers/recommend` — Compute compatibility across all careers.
- `POST /api/careers/select-goal` — Save target career goal on student profile.

## Roadmaps (`/api/roadmap`)
- `POST /api/roadmap/generate` — Generate 3-tier roadmap (returns `409 Conflict` if active progress exists and `confirm_overwrite=false`).
- `GET /api/roadmap` — List student's roadmaps.
- `GET /api/roadmap/{id}` — Retrieve specific roadmap (owner or admin only).
- `PUT /api/roadmap/progress` — Update task status (`pending`, `in_progress`, `completed`) and recalculate progress percentage.

## Resources (`/api/resources`)
- `GET /api/resources` — Filter resources by category, level, or search term.
- `GET /api/resources/{id}` — Get resource by ID.

## Admin (`/api/admin`) — Admin Role Required
- `GET /api/admin/dashboard` — Platform metrics and category analytics.
- `GET /api/admin/students` — Paginated/searchable student directory.
- `PATCH /api/admin/students/{id}/status` — Activate or disable student account.
- `GET /api/admin/assessments` — Paginated assessment analytics.
- `POST /api/admin/careers`, `PUT /api/admin/careers/{id}`, `DELETE /api/admin/careers/{id}` — Career CRUD.
- `GET /api/admin/skills`, `POST /api/admin/skills`, `DELETE /api/admin/skills/{id}` — Skill CRUD.
- `POST /api/admin/resources`, `PUT /api/admin/resources/{id}`, `DELETE /api/admin/resources/{id}` — Resource CRUD.

## AI (`/api/ai`) & Integrations (`/api/integrations`)
- `POST /api/ai/skill-analysis`, `POST /api/ai/career-explanation`, `POST /api/ai/roadmap-generation`, `POST /api/ai/learning-suggestions`, `POST /api/ai/performance-analysis`
- `POST /api/integrations/n8n/trigger`, `POST /api/integrations/n8n/webhook`, `POST /api/integrations/openclaw/run`, `GET /api/integrations/status`
