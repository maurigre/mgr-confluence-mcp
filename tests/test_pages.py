import pytest

from mgr_confluence_mcp.pages import PageReferenceError, parse_page_id

HOST = "empresa.atlassian.net"


@pytest.mark.parametrize(
    "reference",
    [
        "123456",
        " 123456 ",
        "https://empresa.atlassian.net/wiki/spaces/DEV/pages/123456/Tasks+Comercial",
        "https://empresa.atlassian.net/wiki/spaces/DEV/pages/123456",
        "https://empresa.atlassian.net/wiki/spaces/DEV/pages/edit-v2/123456",
        "https://empresa.atlassian.net/wiki/pages/viewpage.action?pageId=123456",
        "https://EMPRESA.atlassian.net/wiki/spaces/DEV/pages/123456/x",
    ],
)
def test_should_extract_page_id_from_supported_references(reference):
    assert parse_page_id(reference, HOST) == "123456"


def test_should_reject_url_from_another_host():
    with pytest.raises(PageReferenceError, match="outra.atlassian.net"):
        parse_page_id("https://outra.atlassian.net/wiki/spaces/DEV/pages/1/x", HOST)


def test_should_reject_short_link_without_page_id():
    with pytest.raises(PageReferenceError, match="link curto"):
        parse_page_id("https://empresa.atlassian.net/wiki/x/AbCd", HOST)


@pytest.mark.parametrize("reference", ["", "abc", "ftp://empresa.atlassian.net/1", "12a"])
def test_should_reject_invalid_references(reference):
    with pytest.raises(PageReferenceError):
        parse_page_id(reference, HOST)
