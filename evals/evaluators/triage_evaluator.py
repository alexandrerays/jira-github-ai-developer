from schemas.triage_result import TriageResult


def evaluate_triage(result: TriageResult, expected_outcome: str) -> dict:
    if expected_outcome == "supported":
        correct = result.supported is True
    elif expected_outcome == "rejected":
        correct = result.supported is False
    elif expected_outcome == "clarification":
        correct = result.requires_clarification is True
    else:
        correct = False

    return {
        "correct": correct,
        "expected": expected_outcome,
        "actual_supported": result.supported,
        "actual_clarification": result.requires_clarification,
    }
