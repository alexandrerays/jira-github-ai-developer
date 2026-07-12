import asyncio
from pathlib import Path

from config.allowed_commands import is_command_allowed
from config.logging import get_logger

logger = get_logger(__name__)

MAX_OUTPUT_SIZE = 50_000


class CommandNotAllowedError(Exception):
    pass


class CommandResult:
    def __init__(self, command: str, returncode: int, stdout: str, stderr: str) -> None:
        self.command = command
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr

    @property
    def success(self) -> bool:
        return self.returncode == 0

    @property
    def output(self) -> str:
        parts = []
        if self.stdout:
            parts.append(self.stdout)
        if self.stderr:
            parts.append(self.stderr)
        return "\n".join(parts)


class CommandRunner:
    """Executes only explicitly allowed commands in a sandboxed workspace."""

    def __init__(self, workspace_dir: Path, timeout: int = 120) -> None:
        self.workspace_dir = workspace_dir
        self.timeout = timeout

    async def run(self, command: str) -> CommandResult:
        if not is_command_allowed(command):
            raise CommandNotAllowedError(f"Command not in allowlist: {command}")

        logger.info("command_runner_executing", command=command)

        parts = command.split()
        try:
            process = await asyncio.create_subprocess_exec(
                *parts,
                cwd=str(self.workspace_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=self._safe_env(),
            )
            stdout_bytes, stderr_bytes = await asyncio.wait_for(
                process.communicate(), timeout=self.timeout
            )
        except TimeoutError:
            process.kill()
            return CommandResult(
                command=command,
                returncode=-1,
                stdout="",
                stderr=f"Command timed out after {self.timeout}s",
            )

        stdout = stdout_bytes.decode(errors="replace")[:MAX_OUTPUT_SIZE]
        stderr = stderr_bytes.decode(errors="replace")[:MAX_OUTPUT_SIZE]

        logger.info(
            "command_runner_completed",
            command=command,
            returncode=process.returncode,
        )
        return CommandResult(
            command=command,
            returncode=process.returncode or 0,
            stdout=stdout,
            stderr=stderr,
        )

    def _safe_env(self) -> dict[str, str]:
        """Return a minimal environment — no credentials."""
        import os

        safe_keys = {"PATH", "HOME", "USER", "LANG", "LC_ALL", "PYTHONPATH", "VIRTUAL_ENV"}
        return {k: v for k, v in os.environ.items() if k in safe_keys}
