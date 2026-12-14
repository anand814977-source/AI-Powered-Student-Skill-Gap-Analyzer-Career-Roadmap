"""FastAPI application entrypoint for AI-Powered Student Skill Gap Analyzer & Career Roadmap."""

from contextlib import asynccontextmanager
import logging
from typing import Any, Dict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    admin,
    ai,
    assessments,
    auth,
    careers,
    integrations,
    resources,
    roadmap,
    skill_gap,
    student,
)
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.database.connection import db_manager
from app.database.indexes import ensure_indexes

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("skillgap.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await db_manager.connect()
    if db_manager.connected and db_manager.db is not None:
        try:
            await ensure_indexes(db_manager.db)
        except Exception as exc:
            logger.warning("Index verification skipped: %s", exc)
    yield
    await db_manager.close()


settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "Production-ready AI-Powered Student Skill Gap Analyzer & Career Roadmap platform "
        "(JD CAP Winter School 2026 - Annexure A, Activity 1)."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(auth.router)
app.include_router(student.router)
app.include_router(assessments.router)
app.include_router(skill_gap.router)
app.include_router(careers.router)
app.include_router(roadmap.router)
app.include_router(resources.router)
app.include_router(admin.router)
app.include_router(ai.router)
app.include_router(integrations.router)


@app.get("/", tags=["Health"])
async def root() -> Dict[str, str]:
    return {
        "service": settings.APP_NAME,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Health"])
async def health_check() -> Dict[str, Any]:
    db_status = await db_manager.ping()
    return {
        "status": "ok" if db_status.get("connected") else "degraded",
        "environment": settings.APP_ENV,
        "database": db_status,
        "integrations": {
            "gemini": "READY" if settings.is_gemini_configured else "NOT_CONFIGURED",
            "n8n": "READY" if settings.is_n8n_configured else "NOT_CONFIGURED",
            "openclaw": "READY" if settings.is_openclaw_configured else "NOT_CONFIGURED",
        },
    }
