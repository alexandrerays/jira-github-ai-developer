from config.settings import Settings


def test_default_settings():
    settings = Settings(environment="local")
    assert settings.environment == "local"
    assert settings.max_changed_files == 8
    assert settings.max_changed_lines == 500
    assert settings.max_agent_retries == 2
    assert settings.max_execution_minutes == 15


def test_github_repository_full():
    settings = Settings(github_owner="myorg", github_repo="myproject")
    assert settings.github_repository_full == "myorg/myproject"


def test_github_defaults():
    settings = Settings(github_token="", github_owner="", github_repo="")
    assert settings.github_base_branch == "main"
    assert settings.github_token == ""
    assert settings.github_owner == ""
    assert settings.github_repo == ""
