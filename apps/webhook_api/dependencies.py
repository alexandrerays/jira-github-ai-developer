from functools import lru_cache

from clients.service_bus import InMemoryQueue, QueueSender, ServiceBusSender
from config.logging import get_logger
from config.settings import Settings, get_settings

logger = get_logger(__name__)

_queue_instance: InMemoryQueue | None = None


@lru_cache
def get_app_settings() -> Settings:
    return get_settings()


def get_queue_instance() -> InMemoryQueue:
    global _queue_instance
    if _queue_instance is None:
        _queue_instance = InMemoryQueue()
    return _queue_instance


def get_queue_sender() -> QueueSender:
    settings = get_app_settings()
    if settings.azure_service_bus_connection_string:
        logger.info("using_service_bus_sender", queue=settings.azure_service_bus_queue)
        return ServiceBusSender(
            connection_string=settings.azure_service_bus_connection_string,
            queue_name=settings.azure_service_bus_queue,
        )
    return get_queue_instance()
