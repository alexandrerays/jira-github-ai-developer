from pydantic import BaseModel


class FileToModify(BaseModel):
    path: str
    purpose: str


class ImplementationPlan(BaseModel):
    summary: str
    files_to_read: list[str]
    files_to_modify: list[FileToModify]
    implementation_steps: list[str]
    test_commands: list[str]
    risks: list[str]
    requires_clarification: bool = False
    clarification_question: str | None = None
    confidence: float = 0.0
