"""n8n automation webhook integration service."""

import hashlib
import hmac
import json
import logging
from typing import Any, Dict, Literal, Optional

import httpx
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.utils.helpers import new_id, utc_now_iso

logger = logging.getLogger("skillgap.integrations.n8n")

N8NEventType = Literal[
    "assessment_completed",
    "skill_gap_analyzed",
    "roadmap_generated",
    "learning_progress_updated",
]


class N8NTriggerPayload(BaseModel):
    event_type: N8NEventType
    user_id: str = Field(..., min_length=1)
    student_email: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)


class N8NService:
    """Sends authenticated webhook triggers to n8n workflows and logs execution status."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()

    def is_configured(self) -> bool:
        return self.settings.is_n8n_configured

    def compute_signature(self, raw_body: bytes) -> str:
        secret = (self.settings.N8N_WEBHOOK_SECRET or "").encode("utf-8")
        if not secret:
            return ""
        return hmac.new(secret, raw_body, hashlib.sha256).hexdigest()

    def verify_incoming_signature(self, raw_body: bytes, provided_secret: Optional[str], provided_sig: Optional[str]) -> bool:
        expected_secret = self.settings.N8N_WEBHOOK_SECRET
        if not expected_secret:
            return False
        if provided_secret and hmac.compare_digest(provided_secret, expected_secret):
            return True
        if provided_sig:
            expected_sig = self.compute_signature(raw_body)
            return hmac.compare_digest(provided_sig, expected_sig)
        return False

    async def trigger_workflow(
        self,
        payload: N8NTriggerPayload,
        db: Any = None,
    ) -> Dict[str, Any]:
        if not self.is_configured():
            result = {
                "status": "NOT_CONFIGURED",
                "configured": False,
                "event_type": payload.event_type,
                "detail": "n8n integration is NOT CONFIGURED. Set N8N_WEBHOOK_URL in .env.",
                "timestamp": utc_now_iso(),
            }
            await self._log_execution(db, payload.user_id, payload.event_type, "NOT_CONFIGURED", result["detail"])
            return result

        envelope = {
            "event_id": new_id(),
            "event_type": payload.event_type,
            "user_id": payload.user_id,
            "student_email": payload.student_email,
            "data": payload.data,
            "triggered_at": utc_now_iso(),
        }
        raw_body = json.dumps(envelope).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "X-N8N-Webhook-Secret": self.settings.N8N_WEBHOOK_SECRET,
            "X-SkillGap-Signature": self.compute_signature(raw_body),
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(self.settings.N8N_WEBHOOK_URL, content=raw_body, headers=headers)
            if 200 <= resp.status_code < 300:
                await self._log_execution(db, payload.user_id, payload.event_type, "SUCCESS", f"HTTP {resp.status_code}")
                return {
                    "status": "SENT",
                    "configured": True,
                    "http_status": resp.status_code,
                    "event_id": envelope["event_id"],
                    "event_type": payload.event_type,
                    "response_preview": resp.text[:300],
                }
            detail = f"n8n webhook returned HTTP {resp.status_code}: {resp.text[:200]}"
            await self._log_execution(db, payload.user_id, payload.event_type, "FAILED", detail)
            return {
                "status": "ERROR",
                "configured": True,
                "http_status": resp.status_code,
                "event_type": payload.event_type,
                "detail": detail,
            }
        except Exception as exc:
            detail = f"Failed to reach n8n webhook: {exc}"
            logger.warning(detail)
            await self._log_execution(db, payload.user_id, payload.event_type, "FAILED", detail)
            return {
                "status": "ERROR",
                "configured": True,
                "event_type": payload.event_type,
                "detail": detail,
            }

    async def _log_execution(
        self, db: Any, user_id: str, event_type: str, status: str, detail: str
    ) -> None:
        if db is None:
            return
        try:
            await db["ai_usage_logs"].insert_one(
                {
                    "id": new_id(),
                    "user_id": user_id,
                    "feature": f"n8n:{event_type}",
                    "provider": "n8n",
                    "model": "webhook",
                    "status": status,
                    "error_message": None if status == "SUCCESS" else detail,
                    "created_at": utc_now_iso(),
                }
            )
        except Exception:
            pass


n8n_service = N8NService()
