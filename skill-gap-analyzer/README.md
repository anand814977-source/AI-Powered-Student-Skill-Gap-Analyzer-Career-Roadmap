# AI-Powered Student Skill Gap Analyzer & Career Roadmap
JD CAP Winter School 2026 – individual project. Status: **Stage 1 (foundation) only**; nothing else is implemented yet.

## Run locally
```bash
cp .env.example .env        # then edit secrets
docker compose up --build   # mongo + backend (+ n8n)
# API docs: http://localhost:8000/docs
```
Without Docker:
```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
pytest -q
```
