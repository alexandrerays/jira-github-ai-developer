from pydantic import BaseModel


class TriageResult(BaseModel):
    supported: bool
    complexity: str
    risk: str
    requires_clarification: bool
    clarification_question: str | None = None
    reasons: list[str] = []
