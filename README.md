# Jira-to-GitHub AI Developer

AI-powered multi-agent system that automatically processes Jira issues and creates GitHub pull requests. Designed for Azure deployment with Microsoft Foundry integration.

## Problem

Development teams spend significant time on well-defined, small tasks that could be automated. This system bridges Jira issue tracking with GitHub code delivery using a multi-agent AI pipeline with human-in-the-loop approval.

## Architecture

```mermaid
graph TD
    A[Jira Issue → AI Ready] --> B[Jira Webhook]
    B --> C[FastAPI Webhook Service]
    C --> D[Azure Service Bus]
    D --> E[Worker Container Apps Job]
    E --> F[Triage Agent]
    F --> G[Planning Agent]
    G --> H[Coding Agent]
    H --> I[Patch Validation]
    I --> J[Test & Lint Execution]
    J --> K[Reviewer Agent]
    K --> L[GitHub PR Created]
    L --> M[Jira → Pull Request Ready]
    M --> N[Human Reviews & Merges]
    N --> O[GitHub Webhook]
    O --> P[Jira → Done]
```

## Sequence Diagram

```mermaid
sequenceDiagram
    participant J as Jira
    participant W as Webhook API
    participant SB as Service Bus
    participant WK as Worker
    participant AI as AI Agents
    participant GH as GitHub
    participant H as Human

    J->>W: Issue moved to AI Ready
    W->>SB: Queue task message
    SB->>WK: Deliver message
    WK->>AI: Triage → Plan → Code → Review
    AI->>WK: Approved patch
    WK->>GH: Create branch & PR
    WK->>J: Update to Pull Request Ready
    H->>GH: Review & merge PR
    GH->>W: Merge webhook
    W->>J: Transition to Done
```

## Agent Responsibilities

| Agent | Purpose |
|-------|---------|
| Triage | Validates task suitability, complexity, and risk |
| Planner | Creates implementation plan from issue requirements |
| Coder | Generates unified diff based on approved plan |
| Reviewer | Reviews implementation against acceptance criteria |

## Azure Services

- Azure Container Apps (webhook API, MCP server)
- Azure Container Apps Jobs (worker)
- Azure Service Bus (event queue)
- Azure Key Vault (secrets)
- Azure Container Registry (images)
- Application Insights (observability)
- Cosmos DB / Table Storage (execution state)
- Managed Identity (authentication)

## Current Status

**Milestone 1: Project Foundation** — Complete

## Local Setup

```bash
# Clone and install
git clone <repository-url>
cd jira-github-ai-developer
make install

# Configure environment
cp .env.example .env
# Edit .env with your credentials
```

### GitHub Token Setup

Create a fine-grained Personal Access Token at https://github.com/settings/tokens?type=beta

Required permissions (scoped to your target repository):

- **Contents**: Read and write (clone, push branches)
- **Pull requests**: Read and write (create PRs, read status)
- **Metadata**: Read (repository info)

Set in `.env`:

```dotenv
GITHUB_TOKEN=github_pat_...
GITHUB_OWNER=your-org
GITHUB_REPO=your-repository
GITHUB_BASE_BRANCH=main
```

The system never pushes directly to the base branch. All changes go through pull requests.

### Run

```bash
make run-webhook
```

## Development Commands

```bash
make install        # Install dependencies
make lint           # Run linter
make format         # Format code
make test           # Run all tests
make test-unit      # Run unit tests only
make run-webhook    # Start webhook API
make run-worker     # Start worker
make run-mcp        # Start MCP server
make docker-build   # Build Docker images
make docker-up      # Run all services via Docker Compose
```

## Testing

```bash
make test           # All tests
make test-unit      # Unit tests only
make test-coverage  # With coverage report
```

## Security Model

- Deterministic security policies (no LLM overrides)
- Blocked directories and file patterns
- Command allowlist for test execution
- Repository allowlist
- No direct-to-main pushes
- No automatic PR merges
- Human approval required before merge

## Known Limitations

- Milestone 1: No Jira integration yet
- Milestone 1: No AI agent implementations yet
- Milestone 1: No Azure Service Bus processing yet
- Local development only; Azure deployment in Milestone 18

## Next Milestone

Milestone 2: Jira webhook integration
