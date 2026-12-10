"""Casos de uso expostos pelas ferramentas MCP."""

from __future__ import annotations

from typing import Any

from mgr_confluence_mcp import tasks
from mgr_confluence_mcp.client import ConfluenceClient, ConfluenceError
from mgr_confluence_mcp.pages import parse_page_id
from mgr_confluence_mcp.storage import markdown_to_storage, to_storage

MAX_APPEND_ATTEMPTS = 3


class ApprovalRequiredError(Exception):
    """O PUT retornou 409 sem que a versao da pagina tenha mudado."""


def _page_summary(page: dict[str, Any], base_url: str) -> dict[str, Any]:
    links = page.get("_links", {})
    webui = links.get("webui")
    base = links.get("base") or f"{base_url}/wiki"
    return {
        "id": page.get("id"),
        "title": page.get("title"),
        "status": page.get("status"),
        "space_id": page.get("spaceId"),
        "parent_id": page.get("parentId"),
        "version": page.get("version", {}).get("number"),
        "url": f"{base}{webui}" if webui else None,
    }


def _storage_value(page: dict[str, Any]) -> str:
    return page.get("body", {}).get("storage", {}).get("value", "")


class ConfluenceService:
    """Orquestra leitura, criacao, atualizacao e append de tarefas."""

    def __init__(self, client: ConfluenceClient, base_url: str, host: str) -> None:
        self._client = client
        self._base_url = base_url
        self._host = host

    def _page_id(self, page: str) -> str:
        return parse_page_id(page, self._host)

    async def get_page(self, page: str, body_format: str = "storage") -> dict[str, Any]:
        data = await self._client.get_page(self._page_id(page), body_format)
        summary = _page_summary(data, self._base_url)
        summary["body_format"] = body_format
        summary["body"] = data.get("body", {}).get(body_format, {}).get("value", "")
        return summary

    async def list_spaces(
        self, keys: list[str] | None, limit: int, cursor: str | None
    ) -> dict[str, Any]:
        data = await self._client.list_spaces(keys, limit, cursor)
        spaces = [
            {"id": item.get("id"), "key": item.get("key"), "name": item.get("name")}
            for item in data["results"]
        ]
        return {"spaces": spaces, "next_cursor": data["next_cursor"]}

    async def create_page(
        self,
        space_id: str,
        title: str,
        content: str,
        content_format: str,
        parent: str | None,
    ) -> dict[str, Any]:
        parent_id = self._page_id(parent) if parent else None
        created = await self._client.create_page(
            space_id, title, to_storage(content, content_format), parent_id
        )
        return _page_summary(created, self._base_url)

    async def update_page(
        self,
        page: str,
        content: str,
        content_format: str,
        title: str | None,
        version_message: str | None,
    ) -> dict[str, Any]:
        page_id = self._page_id(page)
        current = await self._client.get_page(page_id)
        updated = await self._client.update_page(
            page_id,
            title or current["title"],
            to_storage(content, content_format),
            current["version"]["number"] + 1,
            version_message,
        )
        return _page_summary(updated, self._base_url)

    async def next_task_number(self, page: str) -> dict[str, Any]:
        data = await self._client.get_page(self._page_id(page))
        numbers = tasks.task_numbers(_storage_value(data))
        return {
            "page_id": data.get("id"),
            "existing_numbers": numbers,
            "next_number": max(numbers, default=0) + 1,
        }

    async def append_task(
        self,
        page: str,
        title: str,
        content_markdown: str,
        responsible: str | None,
        status: str | None,
        version_message: str | None,
    ) -> dict[str, Any]:
        page_id = self._page_id(page)
        body_storage = markdown_to_storage(content_markdown)
        for _ in range(MAX_APPEND_ATTEMPTS):
            current = await self._client.get_page(page_id)
            storage = _storage_value(current)
            number = tasks.next_task_number(storage)
            heading = tasks.task_heading(number, title, responsible, status)
            version = current["version"]["number"]
            try:
                updated = await self._client.update_page(
                    page_id,
                    current["title"],
                    tasks.append_task(storage, heading, body_storage),
                    version + 1,
                    version_message,
                )
            except ConfluenceError as error:
                if error.status_code != 409:
                    raise
                latest = await self._client.get_page(page_id)
                if latest["version"]["number"] == version:
                    raise ApprovalRequiredError(
                        "O Confluence recusou a atualizacao (409) sem mudanca de versao: "
                        "o espaco provavelmente exige aprovacao de conteudo"
                    ) from error
                continue
            summary = _page_summary(updated, self._base_url)
            summary.update({"task_number": number, "task_heading": heading})
            return summary
        raise ConfluenceError(
            409,
            f"A pagina foi alterada por outra pessoa em {MAX_APPEND_ATTEMPTS} tentativas "
            "seguidas; tente novamente",
            transient=True,
        )
