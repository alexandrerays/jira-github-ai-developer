from pathlib import Path

from config.logging import get_logger

logger = get_logger(__name__)


class Sandbox:
    """Isolated workspace for applying patches and running tests."""

    def __init__(self, workspace_dir: Path) -> None:
        self.workspace_dir = workspace_dir

    async def setup(self) -> None:
        logger.info("sandbox_setup", workspace=str(self.workspace_dir))
        self.workspace_dir.mkdir(parents=True, exist_ok=True)

    async def cleanup(self) -> None:
        logger.info("sandbox_cleanup", workspace=str(self.workspace_dir))
