import asyncio

from apps.worker.orchestrator import Orchestrator
from clients.service_bus import InMemoryQueue, ServiceBusReceiver
from config.logging import configure_logging, get_logger
from config.settings import get_settings

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)


def _build_receiver() -> InMemoryQueue | ServiceBusReceiver:
    if settings.azure_service_bus_connection_string:
        logger.info(
            "using_service_bus_receiver", queue=settings.azure_service_bus_queue
        )
        return ServiceBusReceiver(
            connection_string=settings.azure_service_bus_connection_string,
            queue_name=settings.azure_service_bus_queue,
        )
    logger.info("using_in_memory_queue")
    return InMemoryQueue()


async def main() -> None:
    logger.info("worker_started", environment=settings.environment)
    orchestrator = Orchestrator(settings)
    receiver = _build_receiver()

    logger.info("worker_waiting_for_messages")
    while True:
        message = await receiver.receive()
        if message:
            await orchestrator.handle(message)


if __name__ == "__main__":
    asyncio.run(main())
