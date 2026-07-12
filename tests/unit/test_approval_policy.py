from apps.mcp_server.approval_policy import requires_approval


def test_never_requires_approval():
    assert requires_approval("jira_get_issue", "production") is False
    assert requires_approval("jira_get_issue", "local") is False
    assert requires_approval("github_get_repository", "production") is False


def test_always_requires_approval():
    assert requires_approval("github_create_pull_request", "production") is True
    assert requires_approval("github_create_pull_request", "local") is True


def test_development_only_approval():
    assert requires_approval("jira_add_comment", "local") is True
    assert requires_approval("jira_add_comment", "production") is False
    assert requires_approval("jira_transition_issue", "local") is True
    assert requires_approval("jira_transition_issue", "production") is False


def test_unknown_tool_requires_approval():
    assert requires_approval("unknown_tool", "production") is True
    assert requires_approval("unknown_tool", "local") is True
