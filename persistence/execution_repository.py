from config.logging import get_logger
from persistence.models import ExecutionRecord

logger = get_logger(__name__)


class InMemoryExecutionRepository:
    """In-memory state store for local development and testing."""

    def __init__(self) -> None:
        self._records: dict[str, ExecutionRecord] = {}

    async def save(self, record: ExecutionRecord) -> None:
        self._records[record.execution_id] = record
        logger.debug("execution_record_saved", execution_id=record.execution_id)

    async def get(self, execution_id: str) -> ExecutionRecord | None:
        return self._records.get(execution_id)

    async def update(self, record: ExecutionRecord) -> None:
        self._records[record.execution_id] = record
        logger.debug("execution_record_updated", execution_id=record.execution_id)
