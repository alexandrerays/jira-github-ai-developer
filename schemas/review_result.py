from pydantic import BaseModel


class ReviewResult(BaseModel):
    approved: bool
    acceptance_criteria_covered: bool
    issues: list[str] = []
    recommended_fixes: list[str] = []
    confidence: float = 0.0
