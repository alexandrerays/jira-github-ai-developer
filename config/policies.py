BLOCKED_TASK_CATEGORIES: list[str] = [
    "authentication",
    "authorization",
    "secret rotation",
    "production deployment",
    "cloud infrastructure changes",
    "database schema migrations",
    "dependency upgrades",
    "CI/CD modifications",
]

MAX_CHANGED_FILES_DEFAULT = 8
MAX_CHANGED_LINES_DEFAULT = 500
MAX_AGENT_RETRIES_DEFAULT = 2
MAX_EXECUTION_MINUTES_DEFAULT = 15
