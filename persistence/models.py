from datetime import datetime

from pydantic import BaseModel


class ExecutionRecord(BaseModel):
    execution_id: str
    correlation_id: str
    jira_issue_key: str
    repository: str
    current_state: str
    branch: str | None = None
    pull_request_url: str | None = None
    model_calls: int = 0
    tool_calls: int = 0
    retry_count: int = 0
    error_type: str | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    updated_at: datetime | None = None
    completed_at: datetime | None = None
