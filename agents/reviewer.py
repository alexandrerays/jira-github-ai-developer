from pathlib import Path

from agents.base import AgentClient
from config.logging import get_logger
from schemas.jira_task import JiraTask
from schemas.review_result import ReviewResult

logger = get_logger(__name__)

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "reviewer.md"


class ReviewerAgent:
    def __init__(self, client: AgentClient) -> None:
        self.client = client
        self.system_prompt = PROMPT_PATH.read_text()

    async def run(
        self,
        task: JiraTask,
        diff: str,
        test_output: str,
        lint_output: str,
    ) -> ReviewResult:
        logger.info("reviewer_agent_started", issue_key=task.issue_key)

        user_prompt = (
            f"Issue: {task.issue_key}\n"
            f"Title: {task.title}\n\n"
            f"Acceptance criteria:\n"
            + "\n".join(f"- {c}" for c in task.acceptance_criteria)
            + f"\n\nGit diff:\n```diff\n{diff}\n```\n\n"
            + f"Test output:\n```\n{test_output[:3000]}\n```\n\n"
            + f"Lint output:\n```\n{lint_output[:2000]}\n```\n"
        )

        result = await self.client.generate_structured(
            system_prompt=self.system_prompt,
            user_prompt=user_prompt,
            response_model=ReviewResult,
        )

        logger.info(
            "reviewer_agent_completed",
            issue_key=task.issue_key,
            approved=result.approved,
            confidence=result.confidence,
        )
        return result
