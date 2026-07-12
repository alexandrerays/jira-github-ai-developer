from typing import Protocol

import httpx

from config.logging import get_logger
from schemas.jira_task import JiraTask

logger = get_logger(__name__)


class JiraClientProtocol(Protocol):
    async def get_issue(self, issue_key: str) -> JiraTask: ...
    async def get_transitions(self, issue_key: str) -> list[dict]: ...
    async def transition_issue(self, issue_key: str, transition_name: str) -> None: ...
    async def add_comment(self, issue_key: str, text: str) -> None: ...


class JiraClient:
    """Jira Cloud REST API v3 client using API token authentication."""

    def __init__(self, base_url: str, email: str, api_token: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._email = email
        self._api_token = api_token

    @property
    def _auth(self) -> tuple[str, str]:
        return (self._email, self._api_token)

    @property
    def _headers(self) -> dict[str, str]:
        return {"Accept": "application/json", "Content-Type": "application/json"}

    async def get_issue(self, issue_key: str) -> JiraTask:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self._base_url}/rest/api/3/issue/{issue_key}",
                headers=self._headers,
                auth=self._auth,
            )
            response.raise_for_status()
            data = response.json()

        fields = data["fields"]
        description = self._extract_text(fields.get("description"))

        return JiraTask(
            issue_key=data["key"],
            title=fields.get("summary", ""),
            description=description,
            repository=self._parse_section(description, "Repository"),
            acceptance_criteria=self._parse_list_section(description, "Acceptance criteria"),
            constraints=self._parse_list_section(description, "Constraints"),
            test_commands=self._parse_list_section(description, "Test commands"),
            current_status=fields.get("status", {}).get("name", ""),
        )

    async def get_transitions(self, issue_key: str) -> list[dict]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self._base_url}/rest/api/3/issue/{issue_key}/transitions",
                headers=self._headers,
                auth=self._auth,
            )
            response.raise_for_status()
            return response.json().get("transitions", [])

    async def transition_issue(self, issue_key: str, transition_name: str) -> None:
        transitions = await self.get_transitions(issue_key)
        transition_id = None
        for t in transitions:
            if t["name"].lower() == transition_name.lower():
                transition_id = t["id"]
                break

        if not transition_id:
            available = [t["name"] for t in transitions]
            logger.warning(
                "transition_not_found",
                issue_key=issue_key,
                requested=transition_name,
                available=available,
            )
            return

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self._base_url}/rest/api/3/issue/{issue_key}/transitions",
                headers=self._headers,
                auth=self._auth,
                json={"transition": {"id": transition_id}},
            )
            response.raise_for_status()
        logger.info("issue_transitioned", issue_key=issue_key, to_status=transition_name)

    async def add_comment(self, issue_key: str, text: str) -> None:
        body = {
            "body": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": text}],
                    }
                ],
            }
        }
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self._base_url}/rest/api/3/issue/{issue_key}/comment",
                headers=self._headers,
                auth=self._auth,
                json=body,
            )
            response.raise_for_status()
        logger.info("comment_added", issue_key=issue_key)

    def _extract_text(self, description: dict | None) -> str:
        """Extract plain text from Atlassian Document Format."""
        if not description:
            return ""
        parts: list[str] = []
        self._walk_adf(description, parts)
        return "\n".join(parts)

    def _walk_adf(self, node: dict, parts: list[str]) -> None:
        if node.get("type") == "text":
            parts.append(node.get("text", ""))
        for child in node.get("content", []):
            self._walk_adf(child, parts)

    def _is_section_heading(self, line: str, heading: str) -> bool:
        lower = line.strip().lower()
        heading_lower = heading.lower()
        return lower.startswith(f"## {heading_lower}") or lower == heading_lower

    def _parse_section(self, text: str, heading: str) -> str:
        """Extract the first line after a ## Heading."""
        lines = text.splitlines()
        for i, line in enumerate(lines):
            if self._is_section_heading(line, heading):
                for j in range(i + 1, len(lines)):
                    stripped = lines[j].strip()
                    if stripped and not stripped.startswith("##"):
                        return stripped
        return ""

    def _parse_list_section(self, text: str, heading: str) -> list[str]:
        """Extract bullet items under a ## Heading."""
        lines = text.splitlines()
        items: list[str] = []
        in_section = False
        for line in lines:
            if self._is_section_heading(line, heading):
                in_section = True
                continue
            if in_section:
                if line.strip().startswith("##"):
                    break
                stripped = line.strip().lstrip("- ").strip()
                if stripped:
                    items.append(stripped)
        return items
