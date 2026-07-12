from typing import Protocol


class SecretStore(Protocol):
    async def get_secret(self, name: str) -> str: ...
