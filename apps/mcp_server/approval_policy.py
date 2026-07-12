from enum import Enum


class ApprovalRequired(Enum):
    NEVER = "never"
    IN_DEVELOPMENT = "in_development"
    ALWAYS = "always"


TOOL_POLICIES: dict[str, ApprovalRequired] = {
    "jira_get_issue": ApprovalRequired.NEVER,
    "github_get_repository": ApprovalRequired.NEVER,
    "github_get_check_runs": ApprovalRequired.NEVER,
    "jira_add_comment": ApprovalRequired.IN_DEVELOPMENT,
    "jira_transition_issue": ApprovalRequired.IN_DEVELOPMENT,
    "github_create_pull_request": ApprovalRequired.ALWAYS,
}


def requires_approval(tool_name: str, environment: str) -> bool:
    policy = TOOL_POLICIES.get(tool_name, ApprovalRequired.ALWAYS)
    if policy == ApprovalRequired.NEVER:
        return False
    if policy == ApprovalRequired.ALWAYS:
        return True
    return environment != "production"
