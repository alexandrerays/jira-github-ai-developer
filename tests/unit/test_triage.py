import pytest

from agents.base import MockAgentClient
from agents.triage import TriageAgent, _deterministic_pre_check
from schemas.jira_task import JiraTask
from schemas.triage_result import TriageResult


def _make_task(**overrides) -> JiraTask:
    defaults = {
        "issue_key": "DEV-42",
        "title": "Fix the bug",
        "description": "A clear description of the fix needed",
        "repository": "owner/repo",
        "acceptance_criteria": ["It works", "Tests pass"],
        "constraints": [],
        "test_commands": ["pytest"],
        "current_status": "AI Ready",
    }
    defaults.update(overrides)
    return JiraTask(**defaults)


def test_pre_check_passes_valid_task():
    task = _make_task()
    result = _deterministic_pre_check(task)
    assert result is None


def test_pre_check_rejects_missing_repo():
    task = _make_task(repository="")
    result = _deterministic_pre_check(task)
    assert result is not None
    assert result.supported is False
    assert "No repository specified" in result.reasons


def test_pre_check_rejects_missing_criteria():
    task = _make_task(acceptance_criteria=[])
    result = _deterministic_pre_check(task)
    assert result is not None
    assert result.supported is False


def test_pre_check_allows_constraints_mentioning_blocked_words():
    """Constraints like 'do not change authentication' should NOT block the task."""
    task = _make_task(description="Fix the bug. Do not change authentication.")
    result = _deterministic_pre_check(task)
    assert result is None


def test_pre_check_rejects_missing_title():
    task = _make_task(title="")
    result = _deterministic_pre_check(task)
    assert result is not None
    assert result.supported is False
    assert "No title" in result.reasons


@pytest.mark.asyncio
async def test_triage_agent_uses_pre_check_first():
    task = _make_task(repository="")
    client = MockAgentClient()
    agent = TriageAgent(client)
    result = await agent.run(task)
    assert result.supported is False


@pytest.mark.asyncio
async def test_triage_agent_calls_llm_when_pre_check_passes():
    task = _make_task()
    mock_result = TriageResult(
        supported=True, complexity="small", risk="low", requires_clarification=False
    )
    client = MockAgentClient(responses={"TriageResult": mock_result})
    agent = TriageAgent(client)
    result = await agent.run(task)
    assert result.supported is True
    assert result.complexity == "small"
