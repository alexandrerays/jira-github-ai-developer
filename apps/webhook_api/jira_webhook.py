import hashlib
import hmac
import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Request

from apps.webhook_api.dependencies import get_app_settings, get_queue_sender
from clients.service_bus import QueueSender
from config.logging import get_logger
from config.settings import Settings

logger = get_logger(__name__)

router = APIRouter()


def _verify_webhook_secret(payload_body: bytes, secret: str, signature: str | None) -> bool:
    """Validate webhook signature if a secret is configured."""
    if not secret:
        return True
    if not signature:
        return False
    expected = hmac.new(secret.encode(), payload_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)


def _extract_transition(payload: dict) -> str | None:
    """Extract the destination status name from a Jira webhook changelog."""
    changelog = payload.get("changelog")
    if not changelog:
        return None
    for item in changelog.get("items", []):
        if item.get("field") == "status":
            return item.get("toString")
    return None


def _build_execution_id(issue_key: str, changelog_id: str) -> str:
    """Deterministic idempotency key from issue key + changelog ID."""
    raw = f"{issue_key}:{changelog_id}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


@router.post("/jira")
async def handle_jira_webhook(
    request: Request,
    settings: Settings = Depends(get_app_settings),
    queue: QueueSender = Depends(get_queue_sender),
    x_hub_signature: str | None = Header(None, alias="x-hub-signature"),
) -> dict:
    body = await request.body()

    if settings.jira_webhook_secret:
        if not _verify_webhook_secret(body, settings.jira_webhook_secret, x_hub_signature):
            logger.warning("webhook_invalid_signature")
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

    try:
        payload = await request.json()
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON payload") from exc

    webhook_event = payload.get("webhookEvent", "")
    if webhook_event not in ("jira:issue_updated",):
        return {"status": "ignored", "reason": "irrelevant_event"}

    issue = payload.get("issue")
    if not issue:
        raise HTTPException(status_code=400, detail="Missing issue in payload")

    issue_key = issue.get("key")
    if not issue_key:
        raise HTTPException(status_code=400, detail="Missing issue key")

    to_status = _extract_transition(payload)
    if not to_status:
        return {"status": "ignored", "reason": "no_status_transition"}

    if to_status != settings.jira_status_ai_ready:
        return {"status": "ignored", "reason": "not_ai_ready", "transition_to": to_status}

    changelog_id = str(payload.get("changelog", {}).get("id", "0"))
    execution_id = _build_execution_id(issue_key, changelog_id)

    message = {
        "execution_id": execution_id,
        "jira_issue_key": issue_key,
        "event_type": "jira_ai_ready",
        "created_at": datetime.now(UTC).isoformat(),
        "correlation_id": execution_id,
    }

    await queue.send(message)

    logger.info(
        "jira_webhook_accepted",
        issue_key=issue_key,
        execution_id=execution_id,
        to_status=to_status,
    )

    return {"status": "accepted", "execution_id": execution_id, "issue_key": issue_key}
