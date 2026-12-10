import pytest
from pydantic import SecretStr

from mgr_confluence_mcp.client import ConfluenceClient
from mgr_confluence_mcp.config import Settings
from mgr_confluence_mcp.service import ConfluenceService

BASE_URL = "https://empresa.atlassian.net"
API = f"{BASE_URL}/wiki/api/v2"


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch):
    for key in ("CONFLUENCE_BASE_URL", "CONFLUENCE_EMAIL", "CONFLUENCE_API_TOKEN"):
        monkeypatch.delenv(key, raising=False)


@pytest.fixture
def settings():
    return Settings(
        base_url=BASE_URL,
        email="dev@empresa.com",
        api_token=SecretStr("token-secreto"),
        _env_file=None,
    )


@pytest.fixture
def service(settings):
    return ConfluenceService(ConfluenceClient(settings), settings.base_url, settings.host)


def page_payload(storage="", version=1, page_id="123", title="Tasks"):
    return {
        "id": page_id,
        "title": title,
        "status": "current",
        "spaceId": "999",
        "parentId": None,
        "version": {"number": version},
        "body": {"storage": {"representation": "storage", "value": storage}},
        "_links": {"base": f"{BASE_URL}/wiki", "webui": f"/spaces/DEV/pages/{page_id}"},
    }
