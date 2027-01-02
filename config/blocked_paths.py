import posixpath

BLOCKED_DIRECTORIES: list[str] = [
    ".github/workflows",
    "infra",
    "terraform",
    "migrations",
    "secrets",
]

BLOCKED_FILES: list[str] = [
    ".env",
    ".env.local",
    ".env.production",
    ".env.staging",
]

BLOCKED_EXTENSIONS: list[str] = [
    ".pem",
    ".key",
    ".p12",
    ".pfx",
]


def is_path_blocked(path: str) -> bool:
    # git apply writes "a//b" to "a/b", so compare the collapsed path
    normalized = posixpath.normpath(path).strip("/")

    for blocked_dir in BLOCKED_DIRECTORIES:
        if normalized.startswith(blocked_dir + "/") or normalized == blocked_dir:
            return True

    for blocked_file in BLOCKED_FILES:
        if normalized == blocked_file or normalized.endswith("/" + blocked_file):
            return True

    for ext in BLOCKED_EXTENSIONS:
        if normalized.endswith(ext):
            return True

    return False
