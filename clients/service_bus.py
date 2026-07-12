import asyncio
from typing import Protocol

from config.logging import get_logger

logger = get_logger(__name__)


class QueueSender(Protocol):
    async def send(self, message: dict) -> None: ...


class QueueReceiver(Protocol):
    async def receive(self) -> dict | None: ...


class InMemoryQueue:
    """In-memory queue for local development. Implements both sender and receiver."""

    def __init__(self) -> None:
        self._queue: asyncio.Queue[dict] = asyncio.Queue()
        self._seen_ids: set[str] = set()

    async def send(self, message: dict) -> None:
        message_id = message.get("execution_id", "")
        if message_id in self._seen_ids:
            logger.info("duplicate_message_skipped", execution_id=message_id)
            return
        self._seen_ids.add(message_id)
        await self._queue.put(message)
        logger.info("message_queued", execution_id=message_id)

    async def receive(self) -> dict | None:
        try:
            return await asyncio.wait_for(self._queue.get(), timeout=5.0)
        except TimeoutError:
            return None
