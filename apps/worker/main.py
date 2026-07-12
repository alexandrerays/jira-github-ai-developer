import asyncio

from config.logging import configure_logging, get_logger
from config.settings import get_settings

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)


async def main() -> None:
    logger.info("worker_started", environment=settings.environment)
    logger.info("worker_waiting_for_messages")
    # Worker message loop will be implemented in Milestone 4
    while True:
        await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
