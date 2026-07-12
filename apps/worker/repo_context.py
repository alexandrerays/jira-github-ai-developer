from pathlib import Path

from config.logging import get_logger

logger = get_logger(__name__)

EXCLUDED_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox", "dist", "build"}
EXCLUDED_EXTENSIONS = {".pyc", ".pyo", ".exe", ".dll", ".so", ".bin", ".lock"}
SECRET_FILES = {".env", ".env.local", ".env.production", ".env.staging"}
MAX_FILE_SIZE = 50_000
MAX_FILES_IN_TREE = 500
MAX_SOURCE_FILE_SIZE = 30_000


def collect_repo_context(clone_dir: Path) -> dict:
    """Collect safe repository context for the planning agent."""
    files = _list_files(clone_dir)
    readme = _read_file_safe(clone_dir / "README.md")
    claude_md = _read_file_safe(clone_dir / "CLAUDE.md")
    contributing = _read_file_safe(clone_dir / "CONTRIBUTING.md")

    return {
        "files": files,
        "readme": readme,
        "claude_md": claude_md,
        "contributing": contributing,
    }


def read_source_files(clone_dir: Path, paths: list[str]) -> dict[str, str]:
    """Read specific source files with size limits."""
    result: dict[str, str] = {}
    for path in paths:
        full_path = clone_dir / path
        if not full_path.exists():
            continue
        if full_path.name in SECRET_FILES:
            continue
        try:
            content = full_path.read_text(errors="replace")
            if len(content) <= MAX_SOURCE_FILE_SIZE:
                result[path] = content
        except (OSError, UnicodeDecodeError):
            continue
    return result


def _list_files(root: Path) -> list[str]:
    """List repository files, excluding binaries and secrets."""
    files: list[str] = []
    try:
        for path in sorted(root.rglob("*")):
            if len(files) >= MAX_FILES_IN_TREE:
                break
            if any(part in EXCLUDED_DIRS for part in path.parts):
                continue
            if not path.is_file():
                continue
            if path.suffix in EXCLUDED_EXTENSIONS:
                continue
            if path.name in SECRET_FILES:
                continue
            if path.stat().st_size > MAX_FILE_SIZE:
                continue
            relative = str(path.relative_to(root))
            files.append(relative)
    except OSError:
        pass
    return files


def _read_file_safe(path: Path) -> str:
    """Read a file if it exists and is reasonably sized."""
    if not path.exists():
        return ""
    if path.stat().st_size > MAX_FILE_SIZE:
        return ""
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""
