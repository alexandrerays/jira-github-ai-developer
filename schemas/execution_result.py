from pydantic import BaseModel


class ExecutionResult(BaseModel):
    execution_id: str
    jira_issue_key: str
    success: bool
    branch_name: str | None = None
    pull_request_url: str | None = None
    files_changed: list[str] = []
    test_output: str = ""
    lint_output: str = ""
    error: str | None = None
    stage: str = ""
