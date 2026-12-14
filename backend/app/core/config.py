"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly typed runtime settings."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "SkillGap AI - Student Career Guidance Platform"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-only-change-before-production-32chars"

    # Database
    MONGODB_URI: str = ""
    DATABASE_NAME: str = "student_skill_gap_db"

    # JWT
    JWT_SECRET: str = "dev-jwt-secret-change-in-production-32chars"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Gemini AI
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "text-embedding-004"
    GEMINI_TIMEOUT_SECONDS: float = 30.0
    GEMINI_MAX_RETRIES: int = 3

    # n8n Automation
    N8N_WEBHOOK_URL: str = ""
    N8N_WEBHOOK_SECRET: str = ""

    # OpenClaw Workflow
    OPENCLAW_ENABLED: bool = False
    OPENCLAW_GATEWAY_URL: str = ""
    OPENCLAW_API_TOKEN: str = ""
    OPENCLAW_CLI_PATH: str = "openclaw"

    # MCP
    MCP_API_TOKEN: str = ""
    BACKEND_API_BASE_URL: str = "http://localhost:8000"

    # URLs & CORS
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    CORS_ORIGINS: str = ""

    # Admin Bootstrap
    ADMIN_EMAIL: str = "admin@skillgap.edu"
    ADMIN_PASSWORD: str = "ChangeMeAdmin@2026"
    ADMIN_NAME: str = "Platform Administrator"

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
        ]
        if self.FRONTEND_URL and self.FRONTEND_URL not in origins:
            origins.append(self.FRONTEND_URL.rstrip("/"))
        if self.CORS_ORIGINS:
            for item in self.CORS_ORIGINS.split(","):
                cleaned = item.strip().rstrip("/")
                if cleaned and cleaned not in origins:
                    origins.append(cleaned)
        return origins

    @property
    def is_mongodb_configured(self) -> bool:
        uri = (self.MONGODB_URI or "").strip()
        if not uri:
            return False
        if "<username>" in uri or "<password>" in uri or "<cluster>" in uri:
            return False
        return uri.startswith("mongodb://") or uri.startswith("mongodb+srv://")

    @property
    def is_gemini_configured(self) -> bool:
        key = (self.GEMINI_API_KEY or "").strip()
        return bool(key) and not key.startswith("your-") and not key.startswith("replace-")

    @property
    def is_n8n_configured(self) -> bool:
        url = (self.N8N_WEBHOOK_URL or "").strip()
        return url.startswith("http://") or url.startswith("https://")

    @property
    def is_openclaw_configured(self) -> bool:
        return bool(self.OPENCLAW_ENABLED and (self.OPENCLAW_GATEWAY_URL or self.OPENCLAW_CLI_PATH))


@lru_cache
def get_settings() -> Settings:
    return Settings()
