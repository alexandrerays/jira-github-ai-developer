import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from apps.webhook_api.dependencies import get_app_settings, get_queue_instance
from apps.webhook_api.github_webhook import router as github_router
from apps.webhook_api.jira_webhook import router as jira_router
from apps.worker.orchestrator import Orchestrator
from config.logging import configure_logging, get_logger

settings = get_app_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)


async def _worker_loop() -> None:
    """Background task consuming the in-memory queue (local dev only)."""
    orchestrator = Orchestrator(settings)
    queue = get_queue_instance()
    logger.info("worker_loop_started")
    while True:
        message = await queue.receive()
        if message:
            await orchestrator.handle(message)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("webhook_api_started", environment=settings.environment)
    task = None
    if not settings.azure_service_bus_connection_string:
        task = asyncio.create_task(_worker_loop())
    yield
    if task:
        task.cancel()


app = FastAPI(
    title="Jira-to-GitHub AI Developer",
    description="Webhook service for AI-powered Jira-to-GitHub development workflow",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(jira_router, prefix="/webhooks", tags=["webhooks"])
app.include_router(github_router, prefix="/webhooks", tags=["webhooks"])


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy", "service": "webhook-api"}


@app.get("/ready")
async def ready() -> dict[str, str]:
    return {"status": "ready"}
