from datetime import UTC, datetime

import pytest

from persistence.execution_repository import InMemoryExecutionRepository
from persistence.models import ExecutionRecord


@pytest.mark.asyncio
async def test_save_and_get():
    repo = InMemoryExecutionRepository()
    record = ExecutionRecord(
        execution_id="exec-001",
        correlation_id="corr-001",
        jira_issue_key="DEV-42",
        repository="owner/repo",
        current_state="RECEIVED",
        started_at=datetime.now(UTC),
    )
    await repo.save(record)
    retrieved = await repo.get("exec-001")
    assert retrieved is not None
    assert retrieved.jira_issue_key == "DEV-42"


@pytest.mark.asyncio
async def test_get_nonexistent():
    repo = InMemoryExecutionRepository()
    result = await repo.get("nonexistent")
    assert result is None


@pytest.mark.asyncio
async def test_update():
    repo = InMemoryExecutionRepository()
    record = ExecutionRecord(
        execution_id="exec-002",
        correlation_id="corr-002",
        jira_issue_key="DEV-43",
        repository="owner/repo",
        current_state="RECEIVED",
    )
    await repo.save(record)
    record.current_state = "TRIAGED"
    await repo.update(record)
    retrieved = await repo.get("exec-002")
    assert retrieved is not None
    assert retrieved.current_state == "TRIAGED"
