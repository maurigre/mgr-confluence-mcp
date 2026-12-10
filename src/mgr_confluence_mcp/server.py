"""Servidor MCP (stdio) com ferramentas para o Confluence Cloud REST API v2."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Awaitable
from pathlib import Path
from typing import Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from mgr_confluence_mcp.client import PERMANENT_LABEL, ConfluenceClient, ConfluenceError
from mgr_confluence_mcp.config import DEFAULT_CREDENTIALS_FILE, ConfigurationError, load_settings
from mgr_confluence_mcp.pages import PageReferenceError
from mgr_confluence_mcp.service import ApprovalRequiredError, ConfluenceService

_EXPECTED_ERRORS = (ConfluenceError, PageReferenceError, ApprovalRequiredError, ValueError)

INSTRUCTIONS = (
    "Ferramentas para ler, criar e atualizar paginas do Confluence Cloud. "
    "Paginas podem ser informadas por ID numerico ou URL completa do mesmo site configurado. "
    "Para registrar tarefas numeradas em uma pagina unica use confluence_append_task, "
    "que calcula o proximo numero a partir dos titulos H2 existentes. "
    "Nunca chame confluence_append_task, confluence_create_page ou confluence_update_page sem "
    "antes exibir ao usuario o conteudo exato e a pagina de destino e obter confirmacao "
    "explicita para essa gravacao. "
    "Erros vem rotulados como transitorios (podem ser repetidos) ou permanentes (nao repetir)."
)

READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=True)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True)
OVERWRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=True)


async def _call[T](operation: Awaitable[T]) -> T:
    try:
        return await operation
    except ConfluenceError as error:
        raise ToolError(str(error)) from error
    except _EXPECTED_ERRORS as error:
        raise ToolError(f"{PERMANENT_LABEL} {error}") from error


def build_server(service: ConfluenceService) -> MCPServer:
    """Registra as ferramentas sobre o servico informado."""
    server = MCPServer(name="mgr-confluence", instructions=INSTRUCTIONS)

    @server.tool(annotations=READ_ONLY)
    async def confluence_get_page(
        page: str,
        body_format: Literal["storage", "atlas_doc_format", "view"] = "storage",
    ) -> dict[str, Any]:
        """Le uma pagina (ID ou URL) e devolve metadados, versao e corpo no formato pedido."""
        return await _call(service.get_page(page, body_format))

    @server.tool(annotations=READ_ONLY)
    async def confluence_list_spaces(
        keys: list[str] | None = None, limit: int = 25, cursor: str | None = None
    ) -> dict[str, Any]:
        """Lista espacos (id numerico, key, nome) para descobrir o space_id. Use next_cursor."""
        if not 1 <= limit <= 250:
            raise ToolError("limit deve estar entre 1 e 250")
        return await _call(service.list_spaces(keys, limit, cursor))

    @server.tool(annotations=WRITE)
    async def confluence_create_page(
        space_id: str,
        title: str,
        content: str,
        content_format: Literal["markdown", "storage"] = "markdown",
        parent: str | None = None,
    ) -> dict[str, Any]:
        """Cria e publica uma pagina no espaco (space_id numerico), opcionalmente sob 'parent'."""
        return await _call(service.create_page(space_id, title, content, content_format, parent))

    @server.tool(annotations=OVERWRITE)
    async def confluence_update_page(
        page: str,
        content: str,
        content_format: Literal["markdown", "storage"] = "markdown",
        title: str | None = None,
        version_message: str | None = None,
    ) -> dict[str, Any]:
        """Substitui o corpo inteiro da pagina, incrementando a versao automaticamente."""
        return await _call(
            service.update_page(page, content, content_format, title, version_message)
        )

    @server.tool(annotations=READ_ONLY)
    async def confluence_next_task_number(page: str) -> dict[str, Any]:
        """Informa os numeros de tarefa existentes (H2 'N. ...') e o proximo numero livre."""
        return await _call(service.next_task_number(page))

    @server.tool(annotations=WRITE)
    async def confluence_append_task(
        page: str,
        title: str,
        content_markdown: str,
        responsible: str | None = None,
        status: str | None = None,
        version_message: str | None = None,
    ) -> dict[str, Any]:
        """Acrescenta ao fim da pagina a tarefa 'N. titulo (responsavel - status)' como H2.

        O numero e calculado no momento da gravacao; content_markdown nao deve conter o titulo.
        """
        return await _call(
            service.append_task(page, title, content_markdown, responsible, status, version_message)
        )

    return server


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="mgr-confluence-mcp", description=__doc__)
    parser.add_argument("--base-url", help="URL do site, ex.: https://empresa.atlassian.net")
    parser.add_argument(
        "--credentials-file",
        type=Path,
        default=DEFAULT_CREDENTIALS_FILE,
        help=f"Arquivo KEY=VALUE com as credenciais (padrao: {DEFAULT_CREDENTIALS_FILE})",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Ponto de entrada do servidor MCP via stdio."""
    args = _parse_args(argv)
    try:
        settings = load_settings(args.base_url, args.credentials_file)
    except ConfigurationError as error:
        print(f"mgr-confluence-mcp: {error}", file=sys.stderr)
        raise SystemExit(2) from None
    service = ConfluenceService(ConfluenceClient(settings), settings.base_url, settings.host)
    build_server(service).run("stdio")


if __name__ == "__main__":
    main()
