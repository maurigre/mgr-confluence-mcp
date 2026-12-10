import base64
import json

import httpx
import pytest
import respx

from mgr_confluence_mcp.client import ConfluenceError
from mgr_confluence_mcp.pages import PageReferenceError
from mgr_confluence_mcp.service import ApprovalRequiredError
from tests.conftest import API, page_payload

PAGE_URL = f"{API}/pages/123"


@respx.mock
async def test_should_send_basic_auth_and_storage_format_when_getting_page(service):
    route = respx.get(PAGE_URL).mock(
        return_value=httpx.Response(200, json=page_payload("<p>x</p>", version=7))
    )
    result = await service.get_page("123")
    request = route.calls.last.request
    expected = base64.b64encode(b"dev@empresa.com:token-secreto").decode()
    assert request.headers["Authorization"] == f"Basic {expected}"
    assert request.url.params["body-format"] == "storage"
    assert result["version"] == 7
    assert result["body"] == "<p>x</p>"
    assert result["url"] == "https://empresa.atlassian.net/wiki/spaces/DEV/pages/123"


@respx.mock
async def test_should_accept_page_url_from_configured_host(service):
    respx.get(PAGE_URL).mock(return_value=httpx.Response(200, json=page_payload()))
    result = await service.get_page("https://empresa.atlassian.net/wiki/spaces/DEV/pages/123/T")
    assert result["id"] == "123"


async def test_should_not_call_api_when_url_points_to_another_host(service):
    with respx.mock(assert_all_called=False) as router:
        with pytest.raises(PageReferenceError):
            await service.get_page("https://evil.example.com/wiki/spaces/X/pages/123")
        assert not router.calls


@pytest.mark.parametrize("status", [401, 403, 404])
@respx.mock
async def test_should_raise_confluence_error_with_hint_on_http_failure(service, status):
    respx.get(PAGE_URL).mock(return_value=httpx.Response(status, text="detalhe"))
    with pytest.raises(ConfluenceError) as error:
        await service.get_page("123")
    assert error.value.status_code == status
    assert "token-secreto" not in str(error.value)


@respx.mock
async def test_should_list_spaces_with_comma_separated_keys_and_next_cursor(service):
    route = respx.get(f"{API}/spaces").mock(
        return_value=httpx.Response(
            200,
            json={"results": [{"id": "999", "key": "DEV", "name": "Dev", "type": "global"}]},
            headers={"Link": '</wiki/api/v2/spaces?cursor=abc123&limit=2>; rel="next"'},
        )
    )
    result = await service.list_spaces(["DEV", "OPS"], 2, None)
    assert route.calls.last.request.url.params["keys"] == "DEV,OPS"
    assert result == {
        "spaces": [{"id": "999", "key": "DEV", "name": "Dev"}],
        "next_cursor": "abc123",
    }


@respx.mock
async def test_should_return_no_cursor_on_last_spaces_page(service):
    respx.get(f"{API}/spaces").mock(return_value=httpx.Response(200, json={"results": []}))
    result = await service.list_spaces(None, 25, None)
    assert result["next_cursor"] is None


@respx.mock
async def test_should_create_page_converting_markdown_to_storage(service):
    route = respx.post(f"{API}/pages").mock(
        return_value=httpx.Response(200, json=page_payload(page_id="555", title="Nova"))
    )
    result = await service.create_page("999", "Nova", "**oi**", "markdown", "321")
    sent = json.loads(route.calls.last.request.content)
    assert sent == {
        "spaceId": "999",
        "status": "current",
        "title": "Nova",
        "body": {"representation": "storage", "value": "<p><strong>oi</strong></p>\n"},
        "parentId": "321",
    }
    assert result["id"] == "555"


@respx.mock
async def test_should_create_page_without_parent(service):
    route = respx.post(f"{API}/pages").mock(return_value=httpx.Response(200, json=page_payload()))
    await service.create_page("999", "Nova", "<p>x</p>", "storage", None)
    assert "parentId" not in json.loads(route.calls.last.request.content)


@respx.mock
async def test_should_update_page_with_next_version_and_current_title(service):
    respx.get(PAGE_URL).mock(return_value=httpx.Response(200, json=page_payload(version=4)))
    route = respx.put(PAGE_URL).mock(return_value=httpx.Response(200, json=page_payload(version=5)))
    result = await service.update_page("123", "<p>novo</p>", "storage", None, "via mcp")
    sent = json.loads(route.calls.last.request.content)
    assert sent["version"] == {"number": 5, "message": "via mcp"}
    assert sent["title"] == "Tasks"
    assert sent["id"] == "123"
    assert result["version"] == 5


@respx.mock
async def test_should_report_existing_and_next_task_numbers(service):
    storage = "<h2>Visão</h2><h2>1. A (X - Y)</h2><h2>2. B (X - Y)</h2>"
    respx.get(PAGE_URL).mock(return_value=httpx.Response(200, json=page_payload(storage)))
    result = await service.next_task_number("123")
    assert result == {"page_id": "123", "existing_numbers": [1, 2], "next_number": 3}


@respx.mock
async def test_should_append_task_with_next_number_at_end_of_page(service):
    storage = "<h2>1. A (X - Entregue)</h2><p>a</p>"
    respx.get(PAGE_URL).mock(
        return_value=httpx.Response(200, json=page_payload(storage, version=3))
    )
    route = respx.put(PAGE_URL).mock(return_value=httpx.Response(200, json=page_payload(version=4)))
    result = await service.append_task("123", "Nova task", "**Tipo:** feat", "Ana", None, None)
    sent = json.loads(route.calls.last.request.content)
    assert sent["version"] == {"number": 4}
    assert sent["body"]["value"] == (
        storage + "<h2>2. Nova task (Ana - A fazer)</h2><p><strong>Tipo:</strong> feat</p>\n"
    )
    assert result["task_number"] == 2
    assert result["task_heading"] == "2. Nova task (Ana - A fazer)"


@respx.mock
async def test_should_retry_append_with_new_number_when_page_changed_concurrently(service):
    first = page_payload("<h2>1. A</h2>", version=3)
    changed = page_payload("<h2>1. A</h2><h2>2. B</h2>", version=4)
    respx.get(PAGE_URL).mock(
        side_effect=[
            httpx.Response(200, json=first),
            httpx.Response(200, json=changed),
            httpx.Response(200, json=changed),
        ]
    )
    route = respx.put(PAGE_URL).mock(
        side_effect=[
            httpx.Response(409, text="version conflict"),
            httpx.Response(200, json=page_payload(version=5)),
        ]
    )
    result = await service.append_task("123", "C", "x", None, None, None)
    sent = json.loads(route.calls.last.request.content)
    assert sent["version"]["number"] == 5
    assert result["task_number"] == 3


@respx.mock
async def test_should_raise_approval_error_when_conflict_happens_without_version_change(
    service,
):
    respx.get(PAGE_URL).mock(return_value=httpx.Response(200, json=page_payload(version=3)))
    respx.put(PAGE_URL).mock(return_value=httpx.Response(409, text="approval"))
    with pytest.raises(ApprovalRequiredError, match="aprovacao"):
        await service.append_task("123", "C", "x", None, None, None)


@respx.mock
async def test_should_give_up_after_max_attempts_of_concurrent_changes(service):
    versions = iter(range(1, 20))
    respx.get(PAGE_URL).mock(
        side_effect=lambda request: httpx.Response(200, json=page_payload(version=next(versions)))
    )
    route = respx.put(PAGE_URL).mock(return_value=httpx.Response(409, text="conflict"))
    with pytest.raises(ConfluenceError, match="3 tentativas"):
        await service.append_task("123", "C", "x", None, None, None)
    assert route.call_count == 3


@respx.mock
async def test_should_propagate_non_conflict_errors_on_append_without_retry(service):
    respx.get(PAGE_URL).mock(return_value=httpx.Response(200, json=page_payload()))
    route = respx.put(PAGE_URL).mock(return_value=httpx.Response(400, text="bad"))
    with pytest.raises(ConfluenceError) as error:
        await service.append_task("123", "C", "x", None, None, None)
    assert error.value.status_code == 400
    assert route.call_count == 1


@pytest.mark.parametrize("status", [400, 401, 403, 404, 413])
@respx.mock
async def test_should_label_client_errors_as_permanent(service, status):
    respx.get(PAGE_URL).mock(return_value=httpx.Response(status))
    with pytest.raises(ConfluenceError) as error:
        await service.get_page("123")
    assert error.value.transient is False
    assert str(error.value).startswith("[erro permanente: nao repetir]")


@pytest.mark.parametrize("status", [408, 429, 500, 502, 503])
@respx.mock
async def test_should_label_throttling_and_server_errors_as_transient(service, status):
    respx.get(PAGE_URL).mock(return_value=httpx.Response(status))
    with pytest.raises(ConfluenceError) as error:
        await service.get_page("123")
    assert error.value.transient is True
    assert str(error.value).startswith("[erro transitorio: pode tentar novamente]")


@respx.mock
async def test_should_report_timeout_as_transient_and_possibly_applied(service):
    respx.get(PAGE_URL).mock(side_effect=httpx.ReadTimeout("timeout"))
    with pytest.raises(ConfluenceError) as error:
        await service.get_page("123")
    assert error.value.transient is True
    assert error.value.status_code is None
    assert "pode ter sido aplicada" in str(error.value)


@respx.mock
async def test_should_report_network_failure_as_transient(service):
    respx.get(PAGE_URL).mock(side_effect=httpx.ConnectError("refused"))
    with pytest.raises(ConfluenceError) as error:
        await service.get_page("123")
    assert error.value.transient is True
    assert "falha de rede" in str(error.value)
    assert "refused" in str(error.value)


@respx.mock
async def test_should_report_untrusted_certificate_as_permanent_with_ca_bundle_hint(service):
    respx.get(PAGE_URL).mock(
        side_effect=httpx.ConnectError("[SSL: CERTIFICATE_VERIFY_FAILED] self-signed certificate")
    )
    with pytest.raises(ConfluenceError) as error:
        await service.get_page("123")
    assert error.value.transient is False
    assert "[erro permanente: nao repetir]" in str(error.value)
    assert "CONFLUENCE_CA_BUNDLE" in str(error.value)


@respx.mock
async def test_should_label_exhausted_concurrent_changes_as_transient(service):
    versions = iter(range(1, 20))
    respx.get(PAGE_URL).mock(
        side_effect=lambda request: httpx.Response(200, json=page_payload(version=next(versions)))
    )
    respx.put(PAGE_URL).mock(return_value=httpx.Response(409))
    with pytest.raises(ConfluenceError) as error:
        await service.append_task("123", "C", "x", None, None, None)
    assert error.value.transient is True
