from typing import Protocol

import httpx

from config.logging import get_logger

logger = get_logger(__name__)

GITHUB_API_BASE = "https://api.github.com"


class GitHubClientProtocol(Protocol):
    """Interface for GitHub operations. Allows swapping PAT auth for GitHub App later."""

    async def clone_repository(self, destination: str) -> None: ...
    async def create_branch(self, branch_name: str, base_sha: str) -> None: ...
    async def push_branch(self, workspace_dir: str, branch_name: str) -> None: ...
    async def create_pull_request(self, title: str, body: str, head: str, base: str) -> str: ...
    async def get_pull_request(self, pr_number: int) -> dict: ...
    async def get_default_branch_sha(self) -> str: ...


class GitHubClient:
    """GitHub client using a fine-grained Personal Access Token.

    Scoped to a single repository (GITHUB_OWNER/GITHUB_REPO).
    Never pushes directly to the base branch.
    """

    def __init__(self, token: str, owner: str, repo: str, base_branch: str = "main") -> None:
        self._token = token
        self._owner = owner
        self._repo = repo
        self._base_branch = base_branch

    @property
    def _repo_url(self) -> str:
        return f"{GITHUB_API_BASE}/repos/{self._owner}/{self._repo}"

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def _clone_url(self) -> str:
        return f"https://x-access-token:{self._token}@github.com/{self._owner}/{self._repo}.git"

    async def get_default_branch_sha(self) -> str:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self._repo_url}/git/ref/heads/{self._base_branch}",
                headers=self._headers,
            )
            response.raise_for_status()
            return response.json()["object"]["sha"]

    async def clone_repository(self, destination: str) -> None:
        import asyncio

        clone_url = self._clone_url()
        process = await asyncio.create_subprocess_exec(
            "git",
            "clone",
            "--depth",
            "1",
            "--branch",
            self._base_branch,
            clone_url,
            destination,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()
        if process.returncode != 0:
            error_msg = stderr.decode().replace(self._token, "***")
            raise RuntimeError(f"git clone failed: {error_msg}")
        logger.info(
            "repository_cloned",
            owner=self._owner,
            repo=self._repo,
            destination=destination,
        )

    async def create_branch(self, branch_name: str, base_sha: str) -> None:
        if branch_name == self._base_branch:
            raise ValueError(f"Cannot create branch with same name as base: {self._base_branch}")

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self._repo_url}/git/refs",
                headers=self._headers,
                json={"ref": f"refs/heads/{branch_name}", "sha": base_sha},
            )
            response.raise_for_status()
        logger.info("branch_created", branch=branch_name)

    async def push_branch(self, workspace_dir: str, branch_name: str) -> None:
        import asyncio

        if branch_name == self._base_branch:
            raise ValueError(f"Refusing to push directly to {self._base_branch}")

        process = await asyncio.create_subprocess_exec(
            "git",
            "push",
            "origin",
            branch_name,
            cwd=workspace_dir,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()
        if process.returncode != 0:
            error_msg = stderr.decode().replace(self._token, "***")
            raise RuntimeError(f"git push failed: {error_msg}")
        logger.info("branch_pushed", branch=branch_name)

    async def create_pull_request(self, title: str, body: str, head: str, base: str) -> str:
        if head == self._base_branch:
            raise ValueError(f"Cannot open PR from base branch: {self._base_branch}")

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self._repo_url}/pulls",
                headers=self._headers,
                json={"title": title, "body": body, "head": head, "base": base},
            )
            response.raise_for_status()
            pr_data = response.json()

        pr_url = pr_data["html_url"]
        logger.info("pull_request_created", url=pr_url)
        return pr_url

    async def get_pull_request(self, pr_number: int) -> dict:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self._repo_url}/pulls/{pr_number}",
                headers=self._headers,
            )
            response.raise_for_status()
            return response.json()
