# CLAUDE.md

## Project Objective

Build a production-grade AI developer agent system that processes Jira issues and creates GitHub pull requests. The system uses a multi-agent pipeline with deterministic security enforcement and human-in-the-loop approval.

## Architecture

- **Webhook API** (FastAPI): Receives Jira/GitHub webhooks, publishes to Service Bus.
- **Worker** (Container Apps Job): Consumes messages, orchestrates the agent pipeline.
- **MCP Server** (FastAPI): Exposes controlled Jira/GitHub tools for agents.
- **Agents**: Triage, Planner, Coder, Reviewer — all behind a common protocol.
- **State Machine**: Deterministic orchestration; agents do not choose next states.

## Development Commands

```bash
make install        # Install with dev dependencies
make lint           # Ruff linting
make format         # Ruff formatting
make test           # Run pytest
make run-webhook    # Start webhook API on :8000
make run-worker     # Start worker process
make run-mcp        # Start MCP server on :8001
```

## Coding Standards

- Python 3.12, type hints everywhere.
- Pydantic for all schemas and settings.
- Async where I/O is involved.
- structlog for structured logging.
- Dependency injection via protocols.
- Small modules, single responsibility.
- Tests for all business logic.

## Security Restrictions

- Never log secrets or tokens.
- Never expose credentials to LLM agents.
- Never let LLM execute unrestricted shell commands.
- Never push directly to main.
- Never auto-merge pull requests.
- Deterministic security policies cannot be overridden by agents.
- All write operations must be auditable.

## Current Milestone

Milestone 1: Project Foundation — Complete.

## Known Limitations

- Agent implementations are stubs (NotImplementedError).
- No real external service connections yet.
- Local development only.
- SQLite state store only.
