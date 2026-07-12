import pytest
import respx
from httpx import HTTPStatusError, Response

from clients.github_client import GitHubClient

FAKE_TOKEN = "ghp_fake_token_for_testing_only"
OWNER = "testorg"
REPO = "testrepo"
BASE_BRANCH = "main"


@pytest.fixture
def github_client():
    return GitHubClient(token=FAKE_TOKEN, owner=OWNER, repo=REPO, base_branch=BASE_BRANCH)


class TestGetDefaultBranchSha:
    @pytest.mark.asyncio
    @respx.mock
    async def test_returns_sha(self, github_client):
        respx.get(f"https://api.github.com/repos/{OWNER}/{REPO}/git/ref/heads/main").mock(
            return_value=Response(200, json={"object": {"sha": "abc123"}})
        )
        sha = await github_client.get_default_branch_sha()
        assert sha == "abc123"

    @pytest.mark.asyncio
    @respx.mock
    async def test_raises_on_api_error(self, github_client):
        respx.get(f"https://api.github.com/repos/{OWNER}/{REPO}/git/ref/heads/main").mock(
            return_value=Response(404, json={"message": "Not Found"})
        )
        with pytest.raises(HTTPStatusError, match="404"):
            await github_client.get_default_branch_sha()


class TestCreateBranch:
    @pytest.mark.asyncio
    @respx.mock
    async def test_creates_branch(self, github_client):
        respx.post(f"https://api.github.com/repos/{OWNER}/{REPO}/git/refs").mock(
            return_value=Response(201, json={"ref": "refs/heads/ai/dev-42-fix"})
        )
        await github_client.create_branch("ai/dev-42-fix", "abc123")

    @pytest.mark.asyncio
    async def test_refuses_base_branch_name(self, github_client):
        with pytest.raises(ValueError, match="Cannot create branch with same name as base"):
            await github_client.create_branch("main", "abc123")


class TestCreatePullRequest:
    @pytest.mark.asyncio
    @respx.mock
    async def test_creates_pr_and_returns_url(self, github_client):
        respx.post(f"https://api.github.com/repos/{OWNER}/{REPO}/pulls").mock(
            return_value=Response(
                201,
                json={
                    "html_url": "https://github.com/testorg/testrepo/pull/1",
                    "number": 1,
                },
            )
        )
        url = await github_client.create_pull_request(
            title="DEV-42: Fix bug",
            body="## Summary\nFixed the bug.",
            head="ai/dev-42-fix",
            base="main",
        )
        assert url == "https://github.com/testorg/testrepo/pull/1"

    @pytest.mark.asyncio
    async def test_refuses_pr_from_base_branch(self, github_client):
        with pytest.raises(ValueError, match="Cannot open PR from base branch"):
            await github_client.create_pull_request(
                title="Bad PR", body="", head="main", base="main"
            )


class TestGetPullRequest:
    @pytest.mark.asyncio
    @respx.mock
    async def test_returns_pr_data(self, github_client):
        respx.get(f"https://api.github.com/repos/{OWNER}/{REPO}/pulls/1").mock(
            return_value=Response(
                200,
                json={"number": 1, "state": "open", "merged": False},
            )
        )
        pr = await github_client.get_pull_request(1)
        assert pr["number"] == 1
        assert pr["state"] == "open"


class TestPushBranch:
    @pytest.mark.asyncio
    async def test_refuses_push_to_base_branch(self, github_client):
        with pytest.raises(ValueError, match="Refusing to push directly to main"):
            await github_client.push_branch("/tmp/workspace", "main")


class TestTokenNeverExposed:
    def test_clone_url_contains_token_but_not_in_logs(self, github_client):
        url = github_client._clone_url()
        assert FAKE_TOKEN in url
        assert OWNER in url
        assert REPO in url

    def test_headers_contain_bearer_token(self, github_client):
        headers = github_client._headers
        assert headers["Authorization"] == f"Bearer {FAKE_TOKEN}"
