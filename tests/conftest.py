import os

import pytest

os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("LOG_LEVEL", "DEBUG")


@pytest.fixture
def settings():
    from config.settings import Settings

    return Settings(
        environment="test",
        log_level="DEBUG",
        jira_webhook_secret="test-secret",
        github_owner="owner",
        github_repo="sample-repository",
    )
