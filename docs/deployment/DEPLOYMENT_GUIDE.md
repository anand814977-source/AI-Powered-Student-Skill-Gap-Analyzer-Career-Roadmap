# Deployment Guide (Vercel + Render + MongoDB Atlas)

## 1. MongoDB Atlas Setup
1. Create a free M0 cluster on MongoDB Atlas.
2. Create a database user and allow network access (`0.0.0.0/0` for Render or specific egress IPs).
3. Copy the SRV connection string into `MONGODB_URI`.
4. Run `python scripts/initialize_database.py` and `python scripts/seed_database.py`.
5. Create the Atlas Vector Search index `rag_vector_index` on `rag_documents` (`embedding`, 768 dims, `cosine`).

## 2. Backend Deployment on Render
1. Push repository to GitHub.
2. Create a new **Blueprint** or **Web Service** on Render pointing to `render.yaml` (rootDir: `backend`).
3. Set production secrets in Render Dashboard:
   - `MONGODB_URI`, `DATABASE_NAME`, `JWT_SECRET`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `FRONTEND_URL` (your Vercel URL), `ADMIN_EMAIL`, `ADMIN_PASSWORD`.
4. Verify `GET https://<your-render-url>/health` returns `database.connected: true`.

## 3. Frontend Deployment on Vercel
1. Import repository in Vercel with Root Directory set to `frontend`.
2. Framework preset: **Vite** (`npm run build`, output `dist`).
3. Add environment variable: `VITE_API_BASE_URL=https://<your-render-url>`.
4. `frontend/vercel.json` handles React Router SPA rewrites automatically.

## 4. GitHub Actions CI/CD
`.github/workflows/ci.yml` automatically executes Backend Pytest, MCP stdio verification, Frontend React Testing Library tests, and Frontend production build on every push/PR without storing any secrets in workflow files.
