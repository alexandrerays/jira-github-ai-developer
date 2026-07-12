from functools import lru_cache

from clients.service_bus import InMemoryQueue, QueueSender
from config.settings import Settings, get_settings


@lru_cache
def get_app_settings() -> Settings:
    return get_settings()


_queue_instance: InMemoryQueue | None = None


def get_queue_instance() -> InMemoryQueue:
    global _queue_instance
    if _queue_instance is None:
        _queue_instance = InMemoryQueue()
    return _queue_instance


def get_queue_sender() -> QueueSender:
    return get_queue_instance()
