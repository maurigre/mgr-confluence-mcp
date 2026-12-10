import sys
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

SERVER = Path(sys.executable).parent / "mgr-confluence-mcp"

EXPECTED_TOOLS = {
    "confluence_get_page",
    "confluence_list_spaces",
    "confluence_create_page",
    "confluence_update_page",
    "confluence_next_task_number",
    "confluence_append_task",
}


def _params(tmp_path):
    return StdioServerParameters(
        command=str(SERVER),
        args=[
            "--base-url",
            "https://exemplo.atlassian.net",
            "--credentials-file",
            str(tmp_path / "missing"),
        ],
        env={"CONFLUENCE_EMAIL": "dev@exemplo.com", "CONFLUENCE_API_TOKEN": "fake"},
    )


async def test_should_expose_all_tools_and_reject_foreign_host_over_stdio(tmp_path):
    async with (
        stdio_client(_params(tmp_path)) as (read, write),
        ClientSession(read, write) as session,
    ):
        init = await session.initialize()
        tools = await session.list_tools()
        result = await session.call_tool(
            "confluence_get_page", {"page": "https://outro.example.com/wiki/pages/1"}
        )
    assert init.server_info.name == "mgr-confluence"
    assert {tool.name for tool in tools.tools} == EXPECTED_TOOLS
    assert result.is_error
    assert "outro.example.com" in result.content[0].text
    assert "[erro permanente: nao repetir]" in result.content[0].text
