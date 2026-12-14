"""OpenClaw AI-assisted career mentoring workflow integration."""

import asyncio
import json
import logging
import shutil
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.core.config import Settings, get_settings
from app.utils.helpers import new_id, utc_now_iso

logger = logging.getLogger("skillgap.integrations.openclaw")


class OpenClawWorkflowRequest(BaseModel):
    workflow_type: str = Field(default="weekly_career_digest", max_length=60)
    career_title: str = Field(..., min_length=2, max_length=100)
    weak_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    progress_percentage: float = Field(default=0.0, ge=0.0, le=100.0)


class OpenClawWorkflowOutput(BaseModel):
    coach_message: str = Field(..., min_length=5)
    action_items: List[str] = Field(default_factory=list)
    channel: str = "openclaw"


class OpenClawService:
    """Connects to an OpenClaw Gateway or CLI agent when configured; reports NOT_CONFIGURED otherwise."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()

    def get_status(self) -> Dict[str, Any]:
        cli_found = bool(shutil.which(self.settings.OPENCLAW_CLI_PATH or "openclaw"))
        gateway_set = bool((self.settings.OPENCLAW_GATEWAY_URL or "").strip())
        configured = bool(self.settings.OPENCLAW_ENABLED and (gateway_set or cli_found))
        return {
            "enabled": self.settings.OPENCLAW_ENABLED,
            "configured": configured,
            "gateway_configured": gateway_set,
            "cli_available": cli_found,
            "status": "READY" if configured else "NOT_CONFIGURED",
        }

    async def run_career_workflow(
        self,
        *,
        db: Any,
        user_id: str,
        payload: OpenClawWorkflowRequest,
    ) -> Dict[str, Any]:
        status_info = self.get_status()
        if not status_info["configured"]:
            await self._log(db, user_id, "NOT_CONFIGURED", "OpenClaw is not enabled or configured.")
            return {
                "status": "NOT_CONFIGURED",
                "configured": False,
                "detail": (
                    "OpenClaw AI Workflow is NOT CONFIGURED. Set OPENCLAW_ENABLED=true and "
                    "OPENCLAW_GATEWAY_URL (or install OpenClaw CLI) as documented in docs/ai/OPENCLAW_SETUP.md."
                ),
            }

        prompt = (
            f"Student target career: {payload.career_title}. "
            f"Weak skills: {payload.weak_skills}. Missing skills: {payload.missing_skills}. "
            f"Current roadmap progress: {payload.progress_percentage}%. "
            "Return JSON with keys coach_message (string) and action_items (array of strings)."
        )

        # Prefer OpenClaw HTTP Gateway if configured
        if self.settings.OPENCLAW_GATEWAY_URL:
            try:
                headers = {"Content-Type": "application/json"}
                if self.settings.OPENCLAW_API_TOKEN:
                    headers["Authorization"] = f"Bearer {self.settings.OPENCLAW_API_TOKEN}"
                async with httpx.AsyncClient(timeout=15.0) as client:
                    resp = await client.post(
                        f"{self.settings.OPENCLAW_GATEWAY_URL.rstrip('/')}/api/workflows/run",
                        json={"workflow": payload.workflow_type, "prompt": prompt, "user_id": user_id},
                        headers=headers,
                    )
                resp.raise_for_status()
                validated = OpenClawWorkflowOutput.model_validate(resp.json())
                await self._log(db, user_id, "SUCCESS", None)
                return {"status": "EXECUTED", "configured": True, "output": validated.model_dump()}
            except (httpx.HTTPError, ValidationError, Exception) as exc:
                await self._log(db, user_id, "FAILED", str(exc))
                return {"status": "ERROR", "configured": True, "detail": f"OpenClaw gateway execution failed: {exc}"}

        # Fallback to local OpenClaw CLI if available
        try:
            proc = await asyncio.create_subprocess_exec(
                self.settings.OPENCLAW_CLI_PATH,
                "agent",
                "--message",
                prompt,
                "--json",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=20.0)
            if proc.returncode != 0:
                err_msg = stderr.decode("utf-8", errors="ignore").strip()
                await self._log(db, user_id, "FAILED", err_msg)
                return {"status": "ERROR", "configured": True, "detail": f"OpenClaw CLI error: {err_msg}"}

            parsed = json.loads(stdout.decode("utf-8"))
            validated = OpenClawWorkflowOutput.model_validate(parsed)
            await self._log(db, user_id, "SUCCESS", None)
            return {"status": "EXECUTED", "configured": True, "output": validated.model_dump()}
        except Exception as exc:
            await self._log(db, user_id, "FAILED", str(exc))
            return {"status": "ERROR", "configured": True, "detail": f"OpenClaw CLI execution failed: {exc}"}

    async def _log(self, db: Any, user_id: str, status: str, error_msg: Optional[str]) -> None:
        if db is None:
            return
        try:
            await db["ai_usage_logs"].insert_one(
                {
                    "id": new_id(),
                    "user_id": user_id,
                    "feature": "openclaw_workflow",
                    "provider": "openclaw",
                    "model": "openclaw-agent",
                    "status": status,
                    "error_message": error_msg,
                    "created_at": utc_now_iso(),
                }
            )
        except Exception:
            pass


openclaw_service = OpenClawService()
