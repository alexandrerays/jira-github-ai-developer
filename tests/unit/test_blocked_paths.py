from config.blocked_paths import is_path_blocked


def test_blocked_directory():
    assert is_path_blocked(".github/workflows/ci.yml") is True
    assert is_path_blocked("infra/main.bicep") is True
    assert is_path_blocked("terraform/main.tf") is True
    assert is_path_blocked("migrations/001.sql") is True
    assert is_path_blocked("secrets/key.json") is True


def test_blocked_files():
    assert is_path_blocked(".env") is True
    assert is_path_blocked(".env.local") is True
    assert is_path_blocked(".env.production") is True


def test_blocked_extensions():
    assert is_path_blocked("certs/server.pem") is True
    assert is_path_blocked("keys/private.key") is True


def test_allowed_paths():
    assert is_path_blocked("app/main.py") is False
    assert is_path_blocked("tests/test_api.py") is False
    assert is_path_blocked("src/utils.py") is False
    assert is_path_blocked("README.md") is False


def test_unnormalized_blocked_paths():
    assert is_path_blocked(".github//workflows/ci.yml") is True
    assert is_path_blocked("./.github/workflows/ci.yml") is True
    assert is_path_blocked(".github/./workflows/ci.yml") is True
    assert is_path_blocked("app//.env") is True
