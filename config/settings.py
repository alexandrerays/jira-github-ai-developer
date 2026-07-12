from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "local"
    log_level: str = "INFO"

    # Jira
    jira_base_url: str = ""
    jira_email: str = ""
    jira_api_token: str = ""
    jira_webhook_secret: str = ""

    # Jira statuses
    jira_status_ai_ready: str = "AI Ready"
    jira_status_ai_working: str = "AI Working"
    jira_status_clarification: str = "Needs Clarification"
    jira_status_failed: str = "AI Failed"
    jira_status_pr_ready: str = "Pull Request Ready"
    jira_status_done: str = "Done"

    # Azure Service Bus
    azure_service_bus_namespace: str = ""
    azure_service_bus_queue: str = "jira-development-tasks"
    azure_service_bus_connection_string: str = ""

    # Microsoft Foundry
    foundry_project_endpoint: str = ""
    foundry_model_deployment: str = ""
    foundry_api_key: str = ""

    # GitHub (MVP: fine-grained PAT)
    github_token: str = ""
    github_owner: str = ""
    github_repo: str = ""
    github_base_branch: str = "main"
    github_webhook_secret: str = ""

    # Azure Key Vault (future milestone)
    azure_key_vault_url: str = ""

    # State store
    state_store_mode: str = "sqlite"
    sqlite_path: str = ".data/executions.db"

    # Execution limits
    max_changed_files: int = 8
    max_changed_lines: int = 500
    max_agent_retries: int = 2
    max_execution_minutes: int = 15

    # Server
    host: str = "0.0.0.0"
    port: int = Field(default=8000)

    @property
    def github_repository_full(self) -> str:
        return f"{self.github_owner}/{self.github_repo}"


def get_settings() -> Settings:
    return Settings()
