# Jira-to-GitHub AI Developer

## What is this project?

An autonomous multi-agent AI system that processes Jira issues and delivers pull requests. When a ticket moves to "AI Ready" in Jira, the system triages it, plans the implementation, writes code, runs tests, and opens a PR on GitHub — all without human intervention until the code review stage.

Built as a portfolio demonstration of production-grade AI engineering on Azure.

---

## Architecture Overview

```
Jira Cloud                     Azure                              GitHub
   |                             |                                  |
   |  webhook (issue transition) |                                  |
   +----------------------------->  Webhook API (Container App)     |
                                 |      |                           |
                                 |      v                           |
                                 |  Azure Service Bus               |
                                 |  (jira-development-tasks queue)  |
                                 |      |                           |
                                 |      v                           |
                                 |  Worker (Container Apps Job)     |
                                 |      |                           |
                                 |      +-- Triage Agent            |
                                 |      +-- Planner Agent           |
                                 |      +-- Coder Agent             |
                                 |      +-- Reviewer Agent          |
                                 |      |                           |
                                 |      +-- clone repo, apply patch |
                                 |      +-- run tests in sandbox    |
                                 |      |                           |
                                 |      +-------------------------->+  push branch
                                 |      +-------------------------->+  create PR
                                 |                                  |
                                 |  MCP Server (Container App)      |
                                 |  (human-in-the-loop tooling)     |
```

---

## Azure Services Used

### Azure OpenAI (Microsoft Foundry)

The LLM backbone for all four agents. Accessed via the OpenAI Python SDK (`AsyncAzureOpenAI`) with API key authentication locally and Managed Identity in production.

- **Endpoint**: Azure AI Foundry project endpoint
- **Model**: Deployed chat model (e.g., `gpt-5-mini`)
- **Structured output**: JSON mode with Pydantic schema injection into the system prompt
- **API version**: `2024-10-21`

```python
client = AsyncAzureOpenAI(
    azure_endpoint=self._endpoint,
    api_key=self._api_key,
    api_version="2024-10-21",
)
response = await client.chat.completions.create(
    model=self._model,
    messages=[...],
    response_format={"type": "json_object"},
)
```

### Azure Service Bus

Event-driven decoupling between the webhook receiver and the worker process.

- **Namespace**: Standard tier
- **Queue**: `jira-development-tasks`
- **Local dev**: In-memory queue implementing the same `QueueSender`/`QueueReceiver` protocols
- **Production**: Azure SDK with connection string or Managed Identity
- **Deduplication**: Idempotency keys derived from `{issue_key}:{changelog_id}`

### Azure Container Apps

Hosts the always-on services:

- **Webhook API** (port 8000): Receives Jira/GitHub webhooks, publishes to Service Bus
- **MCP Server** (port 8001): Model Context Protocol tools for human-in-the-loop approval

Configured with health probes (`/health`, `/ready`) for container orchestrator integration.

### Azure Container Apps Jobs

Hosts the **Worker** as an event-triggered job:

- Triggered by Service Bus queue messages
- Runs the full orchestrator pipeline per message
- Scales to zero when idle — no cost when there are no tasks

### Azure Key Vault

Centralized secrets management:

- GitHub PAT
- Jira API token
- Service Bus connection string
- Foundry API key

Protocol-based abstraction (`SecretStore`) allows swapping to environment variables locally.

### Azure Container Registry

Stores Docker images for all three services. CI/CD pushes images on merge to main.

### Application Insights + Log Analytics

Observability stack:

- Structured logging via `structlog` (JSON output, correlation IDs)
- Execution traces with issue key and execution ID propagation
- No secrets ever logged (token scrubbing in error paths)

### Cosmos DB / Azure Table Storage

Execution state persistence:

- Tracks: execution_id, issue_key, current_state, branch, PR URL, retry count, timestamps
- SQLite locally for development, Cosmos DB in production
- Protocol-based (`StateStore`) for implementation swapping

### Managed Identity

Service-to-service authentication without secrets in code:

- Container Apps -> Key Vault
- Container Apps -> Service Bus
- Container Apps -> Azure OpenAI (production)
- Eliminates credential rotation overhead

---

## Multi-Agent Pipeline

### 1. Triage Agent

Decides if the task is suitable for AI implementation.

- **Deterministic pre-check**: Rejects structurally invalid tasks (missing repo, title, acceptance criteria) — cannot be overridden by the LLM
- **LLM assessment**: Evaluates complexity, risk, and whether the task falls within supported categories
- **Output**: `TriageResult` (supported, complexity, risk, requires_clarification)

### 2. Planner Agent

Generates a structured implementation plan.

- Receives: task description, acceptance criteria, constraints, repository context (file tree, README)
- **Deterministic post-validation**: Blocks plans referencing forbidden paths or non-existent files
- **Output**: `ImplementationPlan` (files_to_modify, files_to_read, implementation_steps, test_commands)

### 3. Coder Agent

Produces a unified diff implementing the plan.

- Receives: task, plan, source file contents, and previous error feedback on retries
- **Output format**: Standard unified diff (`git apply` compatible)
- **Post-processing**: Strips markdown fences, ensures trailing newline
- **Retry loop**: Up to 3 attempts with test/lint failure output fed back

### 4. Reviewer Agent

Final quality gate before PR creation.

- Reviews: diff, test output, lint output, acceptance criteria
- **Output**: `ReviewResult` (approved, issues, confidence, acceptance_criteria_covered)
- If not approved: posts issues to Jira, transitions to "AI Failed"

---

## Security Architecture

Security is enforced **deterministically** — the LLM cannot override these policies:

| Policy | Enforcement |
|--------|-------------|
| Blocked paths | `.github/workflows`, `infra/`, `terraform/`, migrations, secrets — rejected at patch validation |
| Path traversal | `..` in any diff path → rejected |
| Absolute paths | `/etc/passwd` style → rejected |
| Command allowlist | Only `pytest`, `ruff`, `mypy` — no arbitrary shell execution |
| File count limit | Max 8 files per patch |
| Line count limit | Max 500 lines per patch |
| Token scrubbing | GitHub PAT replaced with `***` in all error output |
| No auto-merge | AI creates PRs but never merges — human approval required |
| Sandboxed env | Commands run with minimal PATH, no credentials in environment |

---

## Orchestrator State Machine

```
Jira: AI Ready
    |
    v
Transition to "AI Working"
    |
    v
Load Jira issue (parse ADF to plain text)
    |
    v
Validate repository matches configuration
    |
    v
Triage (deterministic + LLM)
    |-- not supported --> comment on Jira, transition to "AI Failed"
    |-- needs clarification --> transition to "Needs Clarification"
    |
    v
Clone repository + install dependencies
    |
    v
Collect repo context (file tree, README, source files)
    |
    v
Plan implementation
    |-- needs clarification --> transition to "Needs Clarification"
    |
    v
Code + Validate + Test loop (max 3 attempts)
    |-- patch invalid --> retry with error feedback
    |-- tests fail --> retry with test output as feedback
    |
    v
Review (LLM)
    |-- not approved --> comment issues, transition to "AI Failed"
    |
    v
Create branch (ai/{issue-key}-{slug})
Commit, push, create PR
    |
    v
Comment PR link on Jira
Transition to "Pull Request Ready"
```

---

## Technical Decisions

### Why protocol-based dependency injection?

Every external service (LLM, GitHub, Jira, queue, secrets, state) is behind a Python `Protocol`. This gives:

- **Testability**: `MockAgentClient` returns pre-configured Pydantic instances; no network calls in tests
- **Local/cloud parity**: In-memory queue locally, Service Bus in Azure — same interface
- **Future-proofing**: Swap Azure OpenAI for another provider without touching agent code

### Why deterministic + LLM split?

Safety-critical decisions (blocked paths, command allowlist, file limits) are code — never delegated to the LLM. Judgment calls (is this task appropriate? is this plan good?) go to the LLM. This prevents prompt injection from bypassing security controls.

### Why unified diffs instead of full file generation?

- Keeps patches small and reviewable
- Works with `git apply` — standard tooling
- Limits blast radius (max 8 files, 500 lines)
- Model output is smaller = fewer tokens, faster, cheaper

### Why retry with feedback?

The coder agent receives test failure output on retries. This dramatically improves success rates because the model can see *why* its previous attempt failed (import errors, assertion mismatches, syntax issues) rather than generating blind.

---

## Infrastructure as Code

Azure infrastructure defined in Bicep (ARM template DSL):

```
infra/bicep/
  main.bicep                    # Entry point, resource group scoped
  modules/
    container_apps.bicep        # Container Apps Environment
    service_bus.bicep            # Service Bus namespace + queue
    key_vault.bicep              # Key Vault for secrets
    monitoring.bicep             # Application Insights + Log Analytics
    registry.bicep               # Container Registry
    state_store.bicep            # Cosmos DB / Table Storage
  parameters.dev.json           # Dev environment parameters
```

Deployment via `infra/scripts/deploy.sh` targeting a resource group.

---

## Local Development Stack

| Component | Local | Production |
|-----------|-------|------------|
| LLM | Azure OpenAI (API key) | Azure OpenAI (Managed Identity) |
| Queue | In-memory (asyncio) | Azure Service Bus |
| State | SQLite | Cosmos DB |
| Secrets | `.env` file | Azure Key Vault |
| Hosting | uvicorn + background task | Container Apps + Jobs |
| Webhook | ngrok tunnel | Public endpoint |

---

## Tech Stack

- **Language**: Python 3.12
- **Framework**: FastAPI (async)
- **LLM SDK**: OpenAI Python SDK (`AsyncAzureOpenAI`)
- **Validation**: Pydantic v2 + Pydantic Settings
- **Logging**: structlog (JSON, structured)
- **Testing**: pytest + pytest-asyncio (61 unit tests)
- **Linting**: ruff
- **CI**: GitHub Actions
- **IaC**: Bicep
- **Containers**: Docker + Docker Compose
