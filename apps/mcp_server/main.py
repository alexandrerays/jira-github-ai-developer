from fastapi import FastAPI

from config.logging import configure_logging, get_logger
from config.settings import get_settings

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)

app = FastAPI(
    title="Jira-to-GitHub AI Developer - MCP Server",
    description="Model Context Protocol server for Jira and GitHub tools",
    version="0.1.0",
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy", "service": "mcp-server"}
