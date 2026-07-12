from schemas.code_patch import CodePatch
from schemas.execution_result import ExecutionResult
from schemas.implementation_plan import FileToModify, ImplementationPlan
from schemas.jira_task import JiraTask
from schemas.review_result import ReviewResult
from schemas.triage_result import TriageResult


def test_jira_task_creation():
    task = JiraTask(
        issue_key="DEV-42",
        title="Add 404 response",
        description="Return 404 when customer not found",
        repository="owner/sample-repository",
        acceptance_criteria=["Returns 404", "Tests pass"],
        constraints=["Do not add dependencies"],
        test_commands=["pytest"],
        current_status="AI Ready",
    )
    assert task.issue_key == "DEV-42"
    assert len(task.acceptance_criteria) == 2


def test_triage_result():
    result = TriageResult(
        supported=True,
        complexity="small",
        risk="low",
        requires_clarification=False,
    )
    assert result.supported is True
    assert result.reasons == []


def test_implementation_plan():
    plan = ImplementationPlan(
        summary="Add 404 handling",
        files_to_read=["app/main.py"],
        files_to_modify=[FileToModify(path="app/customers.py", purpose="Add 404 check")],
        implementation_steps=["Add check", "Return 404"],
        test_commands=["pytest"],
        risks=[],
        confidence=0.9,
    )
    assert plan.confidence == 0.9
    assert len(plan.files_to_modify) == 1


def test_code_patch():
    patch = CodePatch(
        unified_diff="--- a/file.py\n+++ b/file.py\n@@ -1 +1 @@\n-old\n+new",
        files_modified=["file.py"],
        description="Replace old with new",
    )
    assert len(patch.files_modified) == 1


def test_review_result():
    result = ReviewResult(
        approved=True,
        acceptance_criteria_covered=True,
        confidence=0.95,
    )
    assert result.approved is True
    assert result.issues == []


def test_execution_result():
    result = ExecutionResult(
        execution_id="abc123",
        jira_issue_key="DEV-42",
        success=True,
        branch_name="ai/dev-42-add-404",
        pull_request_url="https://github.com/owner/repo/pull/1",
        files_changed=["app/customers.py"],
        stage="completed",
    )
    assert result.success is True
