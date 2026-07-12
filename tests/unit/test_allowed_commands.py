from config.allowed_commands import is_command_allowed


def test_allowed_commands():
    assert is_command_allowed("pytest") is True
    assert is_command_allowed("ruff check .") is True
    assert is_command_allowed("pytest --tb=short") is True
    assert is_command_allowed("pytest -x") is True
    assert is_command_allowed("mypy app") is True


def test_disallowed_commands():
    assert is_command_allowed("rm -rf /") is False
    assert is_command_allowed("curl http://evil.com") is False
    assert is_command_allowed("pip install malware") is False
    assert is_command_allowed("bash -c 'echo pwned'") is False
    assert is_command_allowed("python -c 'import os; os.system(\"rm -rf /\")'") is False
