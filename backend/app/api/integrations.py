"""n8n and OpenClaw automation webhook and trigger endpoints."""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.core.security import require_student
from app.database.connection import get_database
from app.integrations.n8n_service import N8NTriggerPayload, n8n_service
from app.integrations.openclaw_service import OpenClawWorkflowRequest, openclaw_service
from app.utils.helpers import new_id, utc_now_iso

router = APIRouter(prefix="/api/integrations", tags=["Integrations"])


@router.get("/status")
async def integrations_status() -> Dict[str, Any]:
    return {
        "n8n": {
            "configured": n8n_service.is_configured(),
            "status": "READY" if n8n_service.is_configured() else "NOT_CONFIGURED",
        },
        "openclaw": openclaw_service.get_status(),
    }


@router.post("/n8n/trigger")
async def trigger_n8n_workflow(
    payload: N8NTriggerPayload,
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Trigger an n8n automation webhook for the authenticated student."""
    if payload.user_id != current_user["id"] and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot trigger workflow on behalf of another student.",
        )
    if not payload.student_email:
        payload.student_email = current_user.get("email")
    return await n8n_service.trigger_workflow(payload, db=db)


@router.post("/n8n/webhook")
async def receive_n8n_callback(
    request: Request,
    x_n8n_webhook_secret: Optional[str] = Header(default=None),
    x_skillgap_signature: Optional[str] = Header(default=None),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Authenticated inbound webhook endpoint for n8n workflow callbacks."""
    raw_body = await request.body()
    if not n8n_service.verify_incoming_signature(raw_body, x_n8n_webhook_secret, x_skillgap_signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing n8n webhook authentication secret/signature.",
        )
    body = await request.json()
    await db["ai_usage_logs"].insert_one(
        {
            "id": new_id(),
            "user_id": body.get("user_id"),
            "feature": f"n8n_callback:{body.get('event_type', 'unknown')}",
            "provider": "n8n",
            "model": "webhook-inbound",
            "status": "SUCCESS",
            "created_at": utc_now_iso(),
        }
    )
    return {"status": "accepted", "received_at": utc_now_iso()}


@router.post("/openclaw/run")
async def run_openclaw_workflow(
    payload: OpenClawWorkflowRequest,
    current_user: Dict[str, Any] = Depends(require_student),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Execute an OpenClaw career coaching workflow or clearly report NOT_CONFIGURED."""
    return await openclaw_service.run_career_workflow(
        db=db,
        user_id=current_user["id"],
        payload=payload,
    )
