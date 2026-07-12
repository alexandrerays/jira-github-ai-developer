from pathlib import Path

from agents.base import AgentClient
from config.logging import get_logger
from schemas.code_patch import CodePatch
from schemas.implementation_plan import ImplementationPlan
from schemas.jira_task import JiraTask

logger = get_logger(__name__)

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "coder.md"


class CoderAgent:
    def __init__(self, client: AgentClient) -> None:
        self.client = client
        self.system_prompt = PROMPT_PATH.read_text()

    async def run(
        self,
        task: JiraTask,
        plan: ImplementationPlan,
        source_files: dict[str, str],
        previous_error: str = "",
    ) -> CodePatch:
        logger.info("coder_agent_started", issue_key=task.issue_key)

        files_content = ""
        for path, content in source_files.items():
            files_content += f"\n--- {path} ---\n{content}\n"

        plan_str = (
            f"Summary: {plan.summary}\n"
            f"Steps:\n"
            + "\n".join(f"  {i+1}. {s}" for i, s in enumerate(plan.implementation_steps))
            + "\nFiles to modify:\n"
            + "\n".join(f"  - {f.path}: {f.purpose}" for f in plan.files_to_modify)
        )

        user_prompt = (
            f"Issue: {task.issue_key}\n"
            f"Title: {task.title}\n"
            f"Description:\n{task.description}\n\n"
            f"Acceptance criteria:\n"
            + "\n".join(f"- {c}" for c in task.acceptance_criteria)
            + "\n\nConstraints:\n"
            + "\n".join(f"- {c}" for c in task.constraints)
            + f"\n\nImplementation plan:\n{plan_str}\n"
            + f"\nSource files:\n{files_content}\n"
        )

        if previous_error:
            user_prompt += (
                f"\n\nPREVIOUS ATTEMPT FAILED. Fix these errors:\n"
                f"{previous_error}\n"
            )

        user_prompt += "\nReturn ONLY a valid unified diff."

        result = await self.client.generate_structured(
            system_prompt=self.system_prompt,
            user_prompt=user_prompt,
            response_model=CodePatch,
        )

        result.unified_diff = _clean_diff(result.unified_diff)

        logger.info(
            "coder_agent_completed",
            issue_key=task.issue_key,
            files_modified=result.files_modified,
        )
        return result


def _clean_diff(diff: str) -> str:
    """Fix common LLM diff formatting issues."""
    # Strip markdown code fences if wrapped
    stripped = diff.strip()
    if stripped.startswith("```"):
        first_newline = stripped.index("\n")
        stripped = stripped[first_newline + 1:]
        if stripped.endswith("```"):
            stripped = stripped[:-3].strip()

    # Ensure trailing newline
    if not stripped.endswith("\n"):
        stripped += "\n"

    return stripped
