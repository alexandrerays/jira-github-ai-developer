from pathlib import Path

from agents.base import AgentClient
from config.blocked_paths import is_path_blocked
from config.logging import get_logger
from schemas.implementation_plan import ImplementationPlan
from schemas.jira_task import JiraTask

logger = get_logger(__name__)

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "planner.md"


class PlanValidationError(Exception):
    pass


def _validate_plan(plan: ImplementationPlan, repo_files: list[str]) -> list[str]:
    """Deterministic validation of the plan after LLM generation."""
    issues: list[str] = []

    for file in plan.files_to_modify:
        if is_path_blocked(file.path):
            issues.append(f"Blocked path: {file.path}")
        if file.path not in repo_files and not file.purpose.lower().startswith("create"):
            issues.append(f"File does not exist: {file.path}")

    for path in plan.files_to_read:
        if path not in repo_files:
            issues.append(f"Cannot read non-existent file: {path}")

    return issues


class PlannerAgent:
    def __init__(self, client: AgentClient) -> None:
        self.client = client
        self.system_prompt = PROMPT_PATH.read_text()

    async def run(
        self, task: JiraTask, repo_context: dict
    ) -> ImplementationPlan:
        logger.info("planner_agent_started", issue_key=task.issue_key)

        repo_files = repo_context.get("files", [])
        tree_str = "\n".join(repo_files[:200])

        user_prompt = (
            f"Issue: {task.issue_key}\n"
            f"Title: {task.title}\n"
            f"Description:\n{task.description}\n\n"
            f"Repository: {task.repository}\n"
            f"Acceptance criteria:\n"
            + "\n".join(f"- {c}" for c in task.acceptance_criteria)
            + "\n\nConstraints:\n"
            + "\n".join(f"- {c}" for c in task.constraints)
            + "\n\nTest commands:\n"
            + "\n".join(f"- {c}" for c in task.test_commands)
            + f"\n\nRepository file tree:\n{tree_str}\n"
        )

        if repo_context.get("readme"):
            user_prompt += f"\nREADME:\n{repo_context['readme'][:2000]}\n"

        plan = await self.client.generate_structured(
            system_prompt=self.system_prompt,
            user_prompt=user_prompt,
            response_model=ImplementationPlan,
        )

        # Validate plan deterministically
        issues = _validate_plan(plan, repo_files)
        if issues:
            logger.warning(
                "plan_validation_issues",
                issue_key=task.issue_key,
                issues=issues,
            )
            raise PlanValidationError(
                f"Plan has validation issues: {'; '.join(issues)}"
            )

        logger.info(
            "planner_agent_completed",
            issue_key=task.issue_key,
            files_to_modify=len(plan.files_to_modify),
            confidence=plan.confidence,
        )
        return plan
