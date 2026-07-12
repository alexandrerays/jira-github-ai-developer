ALLOWED_TEST_COMMANDS: list[str] = [
    "pytest",
    "pytest --tb=short",
    "pytest -x",
    "ruff check .",
    "mypy app",
]


def is_command_allowed(command: str) -> bool:
    return command.strip() in ALLOWED_TEST_COMMANDS
