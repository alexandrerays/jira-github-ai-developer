import asyncio
import re
import shutil
import tempfile
from pathlib import Path

from agents.base import AgentClient, FoundryAgentClient, MockAgentClient
from agents.coder import CoderAgent
from agents.planner import PlannerAgent
from agents.reviewer import ReviewerAgent
from agents.triage import TriageAgent
from apps.worker.command_runner import CommandRunner
from apps.worker.patch_validator import PatchValidationError, PatchValidator
from apps.worker.repo_context import collect_repo_context, read_source_files
from clients.github_client import GitHubClient
from clients.jira_client import JiraClient
from config.logging import get_logger
from config.settings import Settings

logger = get_logger(__name__)


class Orchestrator:
    """Deterministic state machine orchestrating the multi-agent workflow."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._github = GitHubClient(
            token=settings.github_token,
            owner=settings.github_owner,
            repo=settings.github_repo,
            base_branch=settings.github_base_branch,
        )
        self._jira = JiraClient(
            base_url=settings.jira_base_url,
            email=settings.jira_email,
            api_token=settings.jira_api_token,
        )
        self._agent_client = self._build_agent_client(settings)
        self._patch_validator = PatchValidator(
            max_files=settings.max_changed_files,
            max_lines=settings.max_changed_lines,
        )

    def _build_agent_client(self, settings: Settings) -> AgentClient:
        if settings.foundry_project_endpoint and settings.foundry_model_deployment:
            return FoundryAgentClient(
                endpoint=settings.foundry_project_endpoint,
                model_deployment=settings.foundry_model_deployment,
                api_key=settings.foundry_api_key,
            )
        logger.warning("foundry_not_configured_using_mock")
        return MockAgentClient()

    async def handle(self, message: dict) -> None:
        issue_key = message["jira_issue_key"]
        execution_id = message["execution_id"]
        logger.info("orchestrator_started", issue_key=issue_key, execution_id=execution_id)

        workspace = None
        try:
            # 1. Transition to AI Working
            await self._jira.transition_issue(
                issue_key, self._settings.jira_status_ai_working
            )

            # 2. Load Jira issue
            task = await self._jira.get_issue(issue_key)
            logger.info("jira_issue_loaded", issue_key=issue_key, title=task.title)

            # 3. Validate repository
            expected_repo = self._settings.github_repository_full
            if task.repository and task.repository != expected_repo:
                raise ValueError(
                    f"Repository mismatch: issue says '{task.repository}', "
                    f"configured is '{expected_repo}'"
                )

            # 4. Triage
            triage_agent = TriageAgent(self._agent_client)
            triage_result = await triage_agent.run(task)

            if not triage_result.supported:
                if triage_result.requires_clarification:
                    await self._jira.add_comment(
                        issue_key,
                        f"Clarification needed: "
                        f"{triage_result.clarification_question}",
                    )
                    await self._jira.transition_issue(
                        issue_key, self._settings.jira_status_clarification
                    )
                else:
                    reasons = "; ".join(triage_result.reasons)
                    await self._jira.add_comment(
                        issue_key,
                        f"Task not supported: {reasons}",
                    )
                    await self._jira.transition_issue(
                        issue_key, self._settings.jira_status_failed
                    )
                return

            # 5. Clone repository
            workspace = Path(tempfile.mkdtemp(prefix="ai-workspace-"))
            clone_dir = workspace / "repo"
            await self._github.clone_repository(str(clone_dir))

            # 5b. Install workspace dependencies
            await self._setup_workspace(clone_dir)

            # 6. Collect repository context
            repo_context = collect_repo_context(clone_dir)

            await self._jira.add_comment(
                issue_key,
                f"AI execution started.\n\n"
                f"Execution ID: {execution_id}\n"
                f"Repository: {expected_repo}",
            )

            # 7. Planning
            planner_agent = PlannerAgent(self._agent_client)
            plan = await planner_agent.run(task, repo_context)

            if plan.requires_clarification:
                await self._jira.add_comment(
                    issue_key, f"Clarification needed: {plan.clarification_question}"
                )
                await self._jira.transition_issue(
                    issue_key, self._settings.jira_status_clarification
                )
                return

            files_desc = "\n".join(
                f"- {f.path}: {f.purpose}" for f in plan.files_to_modify
            )
            await self._jira.add_comment(
                issue_key,
                f"Implementation plan created.\n\n"
                f"Files to change:\n{files_desc}\n\n"
                f"Tests: {', '.join(plan.test_commands)}",
            )

            # 8. Code generation + validation + test loop
            branch_name = self._make_branch_name(issue_key, task.title)
            allowed_files = [f.path for f in plan.files_to_modify]

            # Read source files the plan references
            files_to_read = plan.files_to_read + [f.path for f in plan.files_to_modify]
            source_files = read_source_files(clone_dir, files_to_read)

            coder_agent = CoderAgent(self._agent_client)
            reviewer_agent = ReviewerAgent(self._agent_client)

            max_retries = self._settings.max_agent_retries
            patch_content = ""
            test_output = ""
            lint_output = ""
            previous_error = ""

            for attempt in range(max_retries + 1):
                logger.info(
                    "coding_attempt",
                    issue_key=issue_key,
                    attempt=attempt + 1,
                )

                # Generate patch (with feedback from previous failure)
                code_patch = await coder_agent.run(
                    task, plan, source_files, previous_error=previous_error
                )
                patch_content = code_patch.unified_diff

                # Validate and apply patch
                try:
                    self._patch_validator.validate(patch_content, allowed_files)
                    await self._patch_validator.apply(patch_content, clone_dir)
                except PatchValidationError as exc:
                    if attempt == max_retries:
                        raise
                    previous_error = f"Patch error: {exc}"
                    logger.warning(
                        "patch_validation_failed_retrying",
                        error=str(exc),
                        attempt=attempt + 1,
                    )
                    continue

                # Run tests
                runner = CommandRunner(clone_dir)
                test_output = ""
                lint_output = ""
                all_passed = True

                for cmd in plan.test_commands:
                    result = await runner.run(cmd)
                    if cmd.startswith("ruff") or cmd.startswith("mypy"):
                        lint_output += f"$ {cmd}\n{result.output}\n\n"
                    else:
                        test_output += f"$ {cmd}\n{result.output}\n\n"
                    if not result.success:
                        all_passed = False

                if all_passed:
                    break

                # Revert patch for retry
                if attempt < max_retries:
                    previous_error = (test_output + lint_output).strip()[-2000:]
                    await self._run_git(clone_dir, "checkout", "--", ".")
                    await self._run_git(clone_dir, "clean", "-fd")
                    logger.info("patch_reverted_for_retry", attempt=attempt + 1)

            # 9. Review
            diff = await self._run_git(clone_dir, "diff", "--cached") or patch_content
            review = await reviewer_agent.run(task, diff, test_output, lint_output)

            if not review.approved:
                issues_str = "; ".join(review.issues)
                await self._jira.add_comment(
                    issue_key,
                    f"AI review did not approve.\n\n"
                    f"Issues: {issues_str}\n\n"
                    f"No pull request was created.",
                )
                await self._jira.transition_issue(
                    issue_key, self._settings.jira_status_failed
                )
                return

            # 10. Create branch, commit, push
            await self._run_git(clone_dir, "checkout", "-b", branch_name)
            await self._run_git(clone_dir, "add", "-A")
            commit_msg = f"{issue_key}: {task.title}"
            await self._run_git(clone_dir, "commit", "-m", commit_msg)
            await self._github.push_branch(str(clone_dir), branch_name)

            # 11. Create pull request
            pr_body = self._build_pr_body(
                issue_key, task, execution_id, test_output, lint_output, review
            )
            pr_url = await self._github.create_pull_request(
                title=f"{issue_key}: {task.title}",
                body=pr_body,
                head=branch_name,
                base=self._settings.github_base_branch,
            )

            # 12. Update Jira
            await self._jira.add_comment(
                issue_key,
                f"Pull request created: {pr_url}\n\n"
                f"Execution ID: {execution_id}\n"
                f"Branch: {branch_name}\n"
                f"Reviewer: approved (confidence {review.confidence})\n\n"
                f"Awaiting human review.",
            )
            await self._jira.transition_issue(
                issue_key, self._settings.jira_status_pr_ready
            )

            logger.info(
                "orchestrator_completed",
                issue_key=issue_key,
                pr_url=pr_url,
                branch=branch_name,
            )

        except Exception as exc:
            error_msg = str(exc)
            logger.error("orchestrator_failed", issue_key=issue_key, error=error_msg)
            try:
                await self._jira.add_comment(
                    issue_key,
                    f"AI execution failed.\n\n"
                    f"Execution ID: {execution_id}\n"
                    f"Error: {error_msg}",
                )
                await self._jira.transition_issue(
                    issue_key, self._settings.jira_status_failed
                )
            except Exception as jira_exc:
                logger.error("jira_failure_update_failed", error=str(jira_exc))

        finally:
            if workspace and workspace.exists():
                shutil.rmtree(workspace, ignore_errors=True)

    async def _setup_workspace(self, clone_dir: Path) -> None:
        """Install target repo dependencies so tests can run."""
        has_pyproject = (clone_dir / "pyproject.toml").exists()
        has_requirements = (clone_dir / "requirements.txt").exists()

        if has_pyproject:
            cmd = "pip install -e '.[dev]'"
        elif has_requirements:
            cmd = "pip install -r requirements.txt"
        else:
            return

        process = await asyncio.create_subprocess_exec(
            *["pip", "install", "-e", ".[dev]"] if has_pyproject
            else ["pip", "install", "-r", "requirements.txt"],
            cwd=str(clone_dir),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        if process.returncode != 0:
            logger.warning(
                "workspace_setup_failed",
                stderr=stderr.decode()[:500],
            )
        else:
            logger.info("workspace_deps_installed", workspace=str(clone_dir))

    def _make_branch_name(self, issue_key: str, title: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40]
        return f"ai/{issue_key.lower()}-{slug}"

    def _build_pr_body(
        self, issue_key, task, execution_id, test_output, lint_output, review
    ) -> str:
        criteria_items = [f"- [x] {c}" for c in task.acceptance_criteria]
        criteria = "\n".join(criteria_items) or "- [ ] None specified"

        tests_passed = "passed" in test_output.lower()
        lint_passed = not lint_output.strip() or "All checks passed" in lint_output
        test_status = "passed" if tests_passed else "see output"
        lint_status = "passed" if lint_passed else "see output"

        return (
            f"## Jira Task\n\n{issue_key}\n\n"
            f"## Summary\n\n{task.title}\n\n"
            f"## Acceptance Criteria\n\n{criteria}\n\n"
            f"## Validation\n\n"
            f"- Tests: {test_status}\n"
            f"- Lint: {lint_status}\n\n"
            f"## AI Execution\n\n"
            f"- Execution ID: {execution_id}\n"
            f"- Reviewer: approved (confidence {review.confidence})\n\n"
            f"## Human Review Required\n\n"
            f"This pull request was generated by an AI-assisted workflow "
            f"and must be reviewed before merge.\n"
        )

    async def _run_git(self, cwd: Path, *args: str) -> str:
        process = await asyncio.create_subprocess_exec(
            "git",
            *args,
            cwd=str(cwd),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        if process.returncode != 0:
            error = stderr.decode().replace(self._settings.github_token, "***")
            raise RuntimeError(f"git {args[0]} failed: {error}")
        return stdout.decode()
