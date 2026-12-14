# System Architecture

## High-Level Architecture

```
+-------------------------------------------------------------------------+
|                    React 18 + Vite + Tailwind Frontend                  |
|  17 Pages | Protected Routes | Recharts | Axios Client | Toast System   |
+------------------------------------+------------------------------------+
                                     | HTTPS / REST JSON + JWT Bearer
                                     v
+-------------------------------------------------------------------------+
|                        FastAPI Backend (Python)                         |
|  Auth (Argon2 + JWT) | Assessments | Skill Gap Engine | Career Matcher  |
|  Roadmap Service     | Admin RBAC  | Rate Limiter     | Exception Layer |
+----------+------------------+------------------+-------------+----------+
           |                  |                  |             |
           v                  v                  v             v
+------------------+ +----------------+ +--------------+ +---------------+
|  MongoDB Atlas   | | Google Gemini  | | n8n Webhooks | | OpenClaw CLI/ |
| 12 Collections + | | google-genai + | | 4 Automated  | | Gateway Agent |
| $vectorSearch    | | Embeddings API | | Workflows    | | Workflow      |
+------------------+ +----------------+ +--------------+ +---------------+
                                     ^
                                     |
+------------------------------------+------------------------------------+
|              Standalone MCP Server (mcp 2.x MCPServer stdio)            |
|  6 Validated Tools: skills, gap, careers, recommend, roadmap, resources |
+-------------------------------------------------------------------------+
```

## Security Boundaries
1. **Authentication:** Argon2id hashing (`pwdlib`) + HMAC-SHA256 JWT tokens with JTI revocation on logout.
2. **RBAC & Ownership:** `require_student` and `require_admin` FastAPI dependencies. Assessment results and roadmaps verify `record.user_id == current_user.id`.
3. **Server-Side Authority:** Registration forces `role = "student"`. Assessments grade answers against server-only `correct_option` fields that are stripped from `GET /api/assessments`.
4. **Rate Limiting:** Sliding-window per-IP throttling on `/api/auth/*` and `/api/ai/*`.
