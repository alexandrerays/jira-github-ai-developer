
import pytest

from apps.worker.command_runner import CommandNotAllowedError, CommandRunner


@pytest.fixture
def runner(tmp_path):
    return CommandRunner(workspace_dir=tmp_path, timeout=10)


@pytest.mark.asyncio
async def test_allowed_command_runs(runner):
    result = await runner.run("pytest --tb=short")
    # pytest will fail (no tests) but the point is it ran
    assert result.returncode is not None


@pytest.mark.asyncio
async def test_disallowed_command_raises(runner):
    with pytest.raises(CommandNotAllowedError, match="not in allowlist"):
        await runner.run("rm -rf /")


@pytest.mark.asyncio
async def test_disallowed_shell_command_raises(runner):
    with pytest.raises(CommandNotAllowedError):
        await runner.run("bash -c 'echo pwned'")


@pytest.mark.asyncio
async def test_ruff_command_runs(tmp_path):
    # Create a dummy Python file
    (tmp_path / "test.py").write_text("x = 1\n")
    runner = CommandRunner(workspace_dir=tmp_path, timeout=10)
    result = await runner.run("ruff check .")
    assert result.returncode is not None
