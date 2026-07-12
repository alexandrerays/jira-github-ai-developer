from pathlib import Path

from agents.base import AgentClient
from config.logging import get_logger
from schemas.jira_task import JiraTask
from schemas.triage_result import TriageResult

logger = get_logger(__name__)

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "triage.md"


def _deterministic_pre_check(task: JiraTask) -> TriageResult | None:
    """Hard policy checks that cannot be overridden by the LLM.

    Only checks structural issues (missing required fields).
    Category-based rejection is handled by the LLM which can distinguish
    'do not change auth' (constraint) from 'implement auth' (task goal).
    """
    reasons: list[str] = []

    if not task.repository:
        reasons.append("No repository specified")
    if not task.acceptance_criteria:
        reasons.append("No acceptance criteria")
    if not task.title:
        reasons.append("No title")

    if reasons:
        return TriageResult(
            supported=False,
            complexity="unknown",
            risk="high",
            requires_clarification=True,
            clarification_question=f"Please provide: {', '.join(reasons)}",
            reasons=reasons,
        )
    return None


class TriageAgent:
    def __init__(self, client: AgentClient) -> None:
        self.client = client
        self.system_prompt = PROMPT_PATH.read_text()

    async def run(self, task: JiraTask) -> TriageResult:
        logger.info("triage_agent_started", issue_key=task.issue_key)

        # Deterministic checks first
        pre_check = _deterministic_pre_check(task)
        if pre_check is not None:
            logger.info(
                "triage_rejected_by_policy",
                issue_key=task.issue_key,
                reasons=pre_check.reasons,
            )
            return pre_check

        # LLM-based assessment
        user_prompt = (
            f"Issue: {task.issue_key}\n"
            f"Title: {task.title}\n"
            f"Description:\n{task.description}\n\n"
            f"Repository: {task.repository}\n"
            f"Acceptance criteria:\n"
            + "\n".join(f"- {c}" for c in task.acceptance_criteria)
            + "\n\nConstraints:\n"
            + "\n".join(f"- {c}" for c in task.constraints)
        )

        result = await self.client.generate_structured(
            system_prompt=self.system_prompt,
            user_prompt=user_prompt,
            response_model=TriageResult,
        )
        logger.info(
            "triage_agent_completed",
            issue_key=task.issue_key,
            supported=result.supported,
            complexity=result.complexity,
        )
        return result
