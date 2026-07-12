from pydantic import BaseModel


class JiraTask(BaseModel):
    issue_key: str
    title: str
    description: str
    repository: str
    acceptance_criteria: list[str]
    constraints: list[str]
    test_commands: list[str]
    current_status: str
