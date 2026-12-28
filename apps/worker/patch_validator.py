import asyncio
from pathlib import Path

from config.blocked_paths import is_path_blocked
from config.logging import get_logger

logger = get_logger(__name__)


class PatchValidationError(Exception):
    pass


class PatchValidator:
    """Validates unified diffs against security policies before application."""

    def __init__(self, max_files: int = 8, max_lines: int = 500) -> None:
        self.max_files = max_files
        self.max_lines = max_lines

    def validate(self, patch_content: str, allowed_files: list[str]) -> list[str]:
        """Validate a patch. Returns list of files it modifies. Raises on violation."""
        if not patch_content.strip():
            raise PatchValidationError("Empty patch")

        modified_files = self._extract_files(patch_content)
        line_count = len(patch_content.splitlines())

        if len(modified_files) > self.max_files:
            raise PatchValidationError(
                f"Patch modifies {len(modified_files)} files (max {self.max_files})"
            )

        if line_count > self.max_lines:
            raise PatchValidationError(f"Patch has {line_count} lines (max {self.max_lines})")

        for file_path in modified_files:
            if file_path.startswith("/"):
                raise PatchValidationError(f"Absolute path not allowed: {file_path}")
            if ".." in file_path:
                raise PatchValidationError(f"Path traversal not allowed: {file_path}")
            if is_path_blocked(file_path):
                raise PatchValidationError(f"Blocked path: {file_path}")
            if allowed_files and file_path not in allowed_files:
                raise PatchValidationError(f"File not in approved plan: {file_path}")

        return modified_files

    async def apply(self, patch_content: str, workspace_dir: Path) -> None:
        """Apply patch with git apply after check passes."""
        # First do a dry-run check
        check_result = await self._run_git_apply(patch_content, workspace_dir, check_only=True)
        if check_result != 0:
            raise PatchValidationError("git apply --check failed")

        # Actually apply
        apply_result = await self._run_git_apply(patch_content, workspace_dir, check_only=False)
        if apply_result != 0:
            raise PatchValidationError("git apply failed")

        logger.info("patch_applied", workspace=str(workspace_dir))

    async def _run_git_apply(
        self, patch_content: str, workspace_dir: Path, check_only: bool
    ) -> int:
        args = ["git", "apply"]
        if check_only:
            args.append("--check")
        args.append("-")

        process = await asyncio.create_subprocess_exec(
            *args,
            cwd=str(workspace_dir),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate(input=patch_content.encode())
        if process.returncode != 0:
            logger.warning(
                "git_apply_failed",
                check_only=check_only,
                stderr=stderr.decode()[:500],
            )
        return process.returncode or 0

    def _extract_files(self, patch_content: str) -> list[str]:
        """Extract every path a unified diff touches: modified, deleted, renamed or copied."""
        files: list[str] = []
        lines = patch_content.splitlines()
        for index, line in enumerate(lines):
            path: str | None = None
            if line.startswith("+++ "):
                path = self._strip_diff_prefix(line[4:], "b/")
            elif line.startswith("--- "):
                # Only a header when paired with "+++"; a removed "-- text" line is not.
                next_line = lines[index + 1] if index + 1 < len(lines) else ""
                if next_line.startswith("+++ "):
                    path = self._strip_diff_prefix(line[4:], "a/")
            else:
                for header in ("rename from ", "rename to ", "copy from ", "copy to "):
                    if line.startswith(header):
                        path = line[len(header) :]
                        break
            if path is not None and path != "/dev/null":
                files.append(path)
        return list(dict.fromkeys(files))

    @staticmethod
    def _strip_diff_prefix(path: str, prefix: str) -> str:
        # Raw paths are kept as-is for validation (catches absolute paths)
        return path[len(prefix) :] if path.startswith(prefix) else path
