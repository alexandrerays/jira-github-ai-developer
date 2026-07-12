import asyncio
import json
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


class ServiceBusSender:
    """Azure Service Bus sender implementation."""

    def __init__(self, connection_string: str, queue_name: str) -> None:
        self._connection_string = connection_string
        self._queue_name = queue_name

    async def send(self, message: dict) -> None:
        from azure.servicebus import ServiceBusMessage
        from azure.servicebus.aio import ServiceBusClient

        async with ServiceBusClient.from_connection_string(
            self._connection_string
        ) as client:
            async with client.get_queue_sender(self._queue_name) as sender:
                body = json.dumps(message)
                sb_message = ServiceBusMessage(
                    body=body,
                    message_id=message.get("execution_id", ""),
                    subject=message.get("jira_issue_key", ""),
                )
                await sender.send_messages(sb_message)
                logger.info(
                    "message_sent_to_service_bus",
                    execution_id=message.get("execution_id"),
                    queue=self._queue_name,
                )


class ServiceBusReceiver:
    """Azure Service Bus receiver implementation."""

    def __init__(self, connection_string: str, queue_name: str) -> None:
        self._connection_string = connection_string
        self._queue_name = queue_name

    async def receive(self) -> dict | None:
        from azure.servicebus.aio import ServiceBusClient

        async with ServiceBusClient.from_connection_string(
            self._connection_string
        ) as client:
            async with client.get_queue_receiver(
                self._queue_name, max_wait_time=10
            ) as receiver:
                messages = await receiver.receive_messages(
                    max_message_count=1, max_wait_time=10
                )
                if not messages:
                    return None

                msg = messages[0]
                raw_body = b"".join(msg.body)
                body = json.loads(raw_body.decode("utf-8"))
                await receiver.complete_message(msg)
                logger.info(
                    "message_received_from_service_bus",
                    execution_id=body.get("execution_id"),
                )
                return body
