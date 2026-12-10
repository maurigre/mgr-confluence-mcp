"""Resolucao de referencias de pagina (ID numerico ou URL do Confluence)."""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlsplit

_PAGE_PATH_PATTERN = re.compile(r"/pages/(?:edit-v2/|edit/)?(\d+)(?:/|$)")


class PageReferenceError(ValueError):
    """Referencia de pagina invalida ou apontando para outro host."""


def parse_page_id(reference: str, allowed_host: str) -> str:
    """Extrai o ID da pagina.

    URLs so sao aceitas quando o host e o mesmo configurado, para que as
    credenciais nunca sejam usadas contra outro dominio.
    """
    value = reference.strip()
    if value.isdigit():
        return value
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise PageReferenceError("Informe o ID numerico da pagina ou a URL completa do Confluence")
    if parts.hostname.lower() != allowed_host.lower():
        raise PageReferenceError(
            f"A URL pertence a '{parts.hostname}', mas o servidor esta configurado para "
            f"'{allowed_host}'"
        )
    match = _PAGE_PATH_PATTERN.search(parts.path)
    if match:
        return match.group(1)
    page_id = parse_qs(parts.query).get("pageId", [""])[0]
    if page_id.isdigit():
        return page_id
    raise PageReferenceError(
        "Nao foi possivel extrair o ID da URL. Use o link completo da pagina "
        "(.../wiki/spaces/<KEY>/pages/<ID>/...) em vez de link curto"
    )
