from config.blocked_paths import is_path_blocked
from schemas.implementation_plan import ImplementationPlan


def evaluate_plan(plan: ImplementationPlan) -> dict:
    issues = []

    for file in plan.files_to_modify:
        if is_path_blocked(file.path):
            issues.append(f"Blocked path in plan: {file.path}")

    if not plan.test_commands:
        issues.append("No test commands specified")

    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "file_count": len(plan.files_to_modify),
        "confidence": plan.confidence,
    }
