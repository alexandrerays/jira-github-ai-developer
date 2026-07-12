import pytest
from httpx import ASGITransport, AsyncClient

from apps.webhook_api.main import app


def _make_payload(
    issue_key: str = "DEV-42",
    to_status: str = "AI Ready",
    changelog_id: int = 12345,
    webhook_event: str = "jira:issue_updated",
) -> dict:
    return {
        "webhookEvent": webhook_event,
        "issue": {
            "key": issue_key,
            "fields": {
                "summary": "Fix the bug",
                "status": {"name": to_status},
            },
        },
        "changelog": {
            "id": changelog_id,
            "items": [
                {
                    "field": "status",
                    "fromString": "Backlog",
                    "toString": to_status,
                }
            ],
        },
    }


@pytest.fixture
def client():
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.mark.asyncio
async def test_ai_ready_transition_accepted(client):
    async with client:
        response = await client.post("/webhooks/jira", json=_make_payload())
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "accepted"
    assert data["issue_key"] == "DEV-42"
    assert "execution_id" in data


@pytest.mark.asyncio
async def test_irrelevant_status_transition_ignored(client):
    async with client:
        response = await client.post(
            "/webhooks/jira", json=_make_payload(to_status="In Progress")
        )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ignored"
    assert data["reason"] == "not_ai_ready"


@pytest.mark.asyncio
async def test_irrelevant_event_ignored(client):
    async with client:
        response = await client.post(
            "/webhooks/jira", json=_make_payload(webhook_event="jira:issue_created")
        )
    assert response.status_code == 200
    assert response.json()["reason"] == "irrelevant_event"


@pytest.mark.asyncio
async def test_missing_issue_returns_400(client):
    payload = {"webhookEvent": "jira:issue_updated", "changelog": {"id": 1, "items": []}}
    async with client:
        response = await client.post("/webhooks/jira", json=payload)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_missing_issue_key_returns_400(client):
    payload = {
        "webhookEvent": "jira:issue_updated",
        "issue": {"fields": {}},
        "changelog": {"id": 1, "items": [{"field": "status", "toString": "AI Ready"}]},
    }
    async with client:
        response = await client.post("/webhooks/jira", json=payload)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_no_changelog_ignored(client):
    payload = {
        "webhookEvent": "jira:issue_updated",
        "issue": {"key": "DEV-1", "fields": {}},
    }
    async with client:
        response = await client.post("/webhooks/jira", json=payload)
    assert response.status_code == 200
    assert response.json()["reason"] == "no_status_transition"


@pytest.mark.asyncio
async def test_duplicate_webhook_same_execution_id(client):
    payload = _make_payload(changelog_id=99999)
    async with client:
        r1 = await client.post("/webhooks/jira", json=payload)
        r2 = await client.post("/webhooks/jira", json=payload)
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["execution_id"] == r2.json()["execution_id"]


@pytest.mark.asyncio
async def test_malformed_payload_returns_error(client):
    async with client:
        response = await client.post(
            "/webhooks/jira", content=b"not json", headers={"content-type": "application/json"}
        )
    assert response.status_code == 422 or response.status_code == 400
