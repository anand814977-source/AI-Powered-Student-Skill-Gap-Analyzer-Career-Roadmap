import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.db import mongo
from app.db.indexes import create_indexes
from app.routers import auth, student

log = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if get_settings().app_env == "test":  # tests inject an in-memory DB
        yield
        return
    mongo.connect()
    try:
        await create_indexes(mongo.get_db())
    except Exception as exc:  # app still boots; /api/health/db reports the problem
        log.warning("Could not create indexes (is MongoDB running?): %s", exc)
    yield
    mongo.close()


app = FastAPI(title="AI Skill Gap Analyzer & Career Roadmap", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[get_settings().frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(student.router)


@app.get("/api/health", tags=["system"])
async def health():
    return {"status": "ok", "env": get_settings().app_env}


@app.get("/api/health/db", tags=["system"])
async def health_db():
    try:
        await mongo.get_db().command("ping")
        return {"database": "connected"}
    except Exception as exc:
        return {"database": "unreachable", "detail": str(exc)[:120]}
