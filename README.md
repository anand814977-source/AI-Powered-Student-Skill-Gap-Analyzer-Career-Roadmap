# AI-Powered Student Skill Gap Analyzer & Career Roadmap

**Purpose:** JD CAP Winter School 2026 – Annexure A, Activity 1  
**Project Type:** Full-Stack AI-Powered Career Intelligence Platform  

---

## 1. Project Introduction
SkillGap AI is a production-ready full-stack web platform designed to help engineering and computer science students evaluate their real technical competencies, measure quantified skill gaps against industry career roles, discover best-fit career paths, and execute personalized multi-tier learning roadmaps powered by Google Gemini and Retrieval-Augmented Generation (RAG).

## 2. Problem Statement
Students frequently prepare for technical placements without an objective measure of their actual proficiency or visibility into which skills matter most for target roles. Generic roadmaps ignore a student's verified strengths, academic background, and specific gaps.

## 3. Project Objectives
- Evaluate student proficiency objectively using timed, difficulty-tiered MCQ assessments across 13 domains.
- Compute deterministic skill gaps (`Required Level - Current Level`) and role readiness without LLM hallucination.
- Rank 7 industry tech careers using a transparent weighted compatibility formula.
- Ground Google Gemini explanations and personalized roadmaps in curated career knowledge via MongoDB Vector Search RAG.
- Provide secure role-based dashboards for Students and Administrators, plus n8n webhooks, OpenClaw workflow integration, and an official MCP Server.

## 4. Project Features
- **Student Authentication & Profile:** Argon2 password hashing, JWT authentication, token revocation on logout, college/branch/year profile, technical skills, and career interests.
- **13-Domain Skill Assessments:** Python, Java, C++, JavaScript, HTML/CSS, Database Management, SQL, Web Development, Artificial Intelligence, Machine Learning, Data Structures, Problem Solving, Communication Skills.
- **AI Skill Gap Analyzer:** Deterministic gap math + RAG-grounded Gemini recommendations.
- **AI Career Recommendation:** 7 target roles with compatibility breakdown, courses, opportunities, and goal selection.
- **AI Career Roadmap & Progress Tracker:** Beginner/Intermediate/Advanced tiers, weekly tasks, monthly milestones, overwrite protection, and live progress persistence.
- **Interactive Dashboards:** Recharts radar, area, and bar charts for students; platform-wide analytics and CRUD management for administrators.
- **Automation & Agent Protocols:** n8n webhook triggers, OpenClaw workflow bridge, and standalone MCP Server with 6 validated tools.

## 5. Technology Stack
- **Frontend:** React 18, Vite, Tailwind CSS, React Router, Axios, Recharts, Lucide React, React Hook Form, Vitest + React Testing Library.
- **Backend:** Python, FastAPI, Pydantic v2, Motor / PyMongo, PyJWT, `pwdlib` (Argon2), Pytest.
- **Database:** MongoDB Atlas + MongoDB Vector Search (`rag_documents` collection).
- **AI & Integrations:** Official `google-genai` SDK, Gemini Embeddings, RAG pipeline, n8n Webhooks, OpenClaw AI Workflow, Official `mcp` SDK (`MCPServer`).
- **DevOps:** Docker, Docker Compose, GitHub Actions CI/CD, Vercel (Frontend), Render (Backend).

## 6. System Architecture
See [SYSTEM_ARCHITECTURE.md](docs/architecture/SYSTEM_ARCHITECTURE.md) for component diagrams, security boundaries, and data flows.

## 7. Installation Instructions

### Backend Setup
```bash
cd backend
python -m venv .venv
# Windows:
.\.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
```

### Frontend Setup
```bash
cd frontend
npm install
```

### Run Locally
1. Copy `.env.example` to `.env` at the project root and populate `MONGODB_URI`, `JWT_SECRET`, and `GEMINI_API_KEY`.
2. Initialize database indexes and seed catalog:
```bash
python scripts/initialize_database.py
python scripts/seed_database.py
```
3. Start FastAPI backend:
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
4. Start React frontend:
```bash
cd frontend
npm run dev
```
Open `http://localhost:5173` (Frontend) and `http://localhost:8000/docs` (Swagger API docs).

## 8. Environment Variables
See `.env.example` for the complete list (`MONGODB_URI`, `DATABASE_NAME`, `JWT_SECRET`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_EMBEDDING_MODEL`, `N8N_WEBHOOK_URL`, `N8N_WEBHOOK_SECRET`, `OPENCLAW_ENABLED`, `FRONTEND_URL`, `BACKEND_URL`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`).

## 9. Database Setup
Detailed schema, indexes, and MongoDB Atlas Vector Search configuration are documented in [DATABASE_DESIGN.md](docs/database/DATABASE_DESIGN.md).

## 10. API Documentation
Interactive OpenAPI Swagger UI is served at `/docs`. Full endpoint reference is in [API_DOCUMENTATION.md](docs/api/API_DOCUMENTATION.md).

## 11. Gemini API Setup
See [AI_INTEGRATION.md](docs/ai/AI_INTEGRATION.md).

## 12. RAG Setup
See [RAG_ARCHITECTURE.md](docs/ai/RAG_ARCHITECTURE.md).

## 13. n8n Setup
See [N8N_WORKFLOWS.md](docs/ai/N8N_WORKFLOWS.md).

## 14. OpenClaw Setup
See [OPENCLAW_SETUP.md](docs/ai/OPENCLAW_SETUP.md).

## 15. MCP Setup
See [MCP_DOCUMENTATION.md](docs/ai/MCP_DOCUMENTATION.md).

## 16. Testing Instructions
```bash
# Backend Pytest suite
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend React Testing Library suite
cd frontend
npm test

# MCP Server live stdio tool verification
.\backend\.venv\Scripts\python.exe .\mcp-server\test_client.py
```

## 17. Docker Instructions
```bash
cp .env.example .env
# Fill in MONGODB_URI, JWT_SECRET, GEMINI_API_KEY in .env
docker compose up --build
```

## 18. Deployment Instructions
Full Vercel + Render + MongoDB Atlas deployment guide is in [DEPLOYMENT_GUIDE.md](docs/deployment/DEPLOYMENT_GUIDE.md).
