"""Cliente HTTP assincrono para a REST API v2 do Confluence Cloud.

Endpoints e campos conferidos no OpenAPI oficial da Atlassian
(https://dac-static.atlassian.com/cloud/confluence/openapi-v2.v3.json).
"""

from __future__ import annotations

import ssl
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx

from mgr_confluence_mcp.config import Settings

API_PREFIX = "/wiki/api/v2"
MAX_ERROR_DETAIL = 500


TRANSIENT_LABEL = "[erro transitorio: pode tentar novamente]"
PERMANENT_LABEL = "[erro permanente: nao repetir]"


def is_transient_status(status_code: int) -> bool:
    """Timeout (408), conflito (409), limite de requisicoes (429) e falhas 5xx."""
    return status_code in (408, 409, 429) or status_code >= 500


class ConfluenceError(Exception):
    """Erro devolvido pela API do Confluence, rotulado como transitorio ou permanente."""

    def __init__(self, status_code: int | None, message: str, transient: bool) -> None:
        label = TRANSIENT_LABEL if transient else PERMANENT_LABEL
        prefix = f"HTTP {status_code}: " if status_code else ""
        super().__init__(f"{label} {prefix}{message}")
        self.status_code = status_code
        self.transient = transient


_STATUS_HINTS = {
    400: "requisicao invalida",
    401: "credenciais invalidas: confira CONFLUENCE_EMAIL e CONFLUENCE_API_TOKEN",
    403: "o usuario autenticado nao tem permissao para este recurso",
    404: "recurso nao encontrado ou sem permissao de leitura",
    408: "tempo de resposta esgotado no Confluence",
    409: "conflito ao salvar (versao desatualizada ou aprovacao de conteudo exigida)",
    413: "conteudo grande demais para a API",
    429: "limite de requisicoes excedido",
}


def _error_from_response(response: httpx.Response) -> ConfluenceError:
    status = response.status_code
    detail = response.text[:MAX_ERROR_DETAIL].strip()
    default_hint = "erro no servidor do Confluence" if status >= 500 else "falha na chamada da API"
    hint = _STATUS_HINTS.get(status, default_hint)
    message = f"{hint}. Detalhe: {detail}" if detail else hint
    return ConfluenceError(status, message, is_transient_status(status))


def _next_cursor(response: httpx.Response) -> str | None:
    next_link = response.links.get("next", {}).get("url")
    if not next_link:
        return None
    return parse_qs(urlsplit(next_link).query).get("cursor", [None])[0]


def _transport_error(error: httpx.TransportError) -> ConfluenceError:
    detail = str(error)[:MAX_ERROR_DETAIL]
    if "CERTIFICATE_VERIFY_FAILED" in detail:
        return ConfluenceError(
            None,
            "certificado SSL do Confluence nao confiavel. Se a rede usa proxy de inspecao TLS, "
            "aponte CONFLUENCE_CA_BUNDLE para o arquivo PEM com a CA da empresa "
            f"({detail})",
            transient=False,
        )
    reason = f": {detail}" if detail else ""
    return ConfluenceError(
        None, f"falha de rede ao acessar o Confluence ({type(error).__name__}{reason})", True
    )


class ConfluenceClient:
    """Operacoes de pagina e espaco da API v2 usando Basic Auth (e-mail + API token)."""

    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self._settings = settings
        self._transport = transport
        self._verify: ssl.SSLContext | bool | None = None

    def _ssl_verify(self) -> ssl.SSLContext | bool:
        if self._verify is None:
            cafile = self._settings.trusted_cas()
            self._verify = ssl.create_default_context(cafile=str(cafile)) if cafile else True
        return self._verify

    def _http(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=f"{self._settings.base_url}{API_PREFIX}",
            auth=httpx.BasicAuth(self._settings.email, self._settings.api_token.get_secret_value()),
            headers={"Accept": "application/json"},
            timeout=self._settings.timeout_seconds,
            follow_redirects=False,
            verify=self._ssl_verify(),
            transport=self._transport,
        )

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> httpx.Response:
        try:
            async with self._http() as http:
                response = await http.request(method, path, params=params, json=json)
        except httpx.TimeoutException as error:
            raise ConfluenceError(
                None,
                f"tempo esgotado ({type(error).__name__}); a gravacao pode ter sido aplicada",
                transient=True,
            ) from None
        except httpx.TransportError as error:
            raise _transport_error(error) from None
        if response.is_error:
            raise _error_from_response(response)
        return response

    async def get_page(self, page_id: str, body_format: str = "storage") -> dict[str, Any]:
        """GET /pages/{id} com o corpo no formato pedido."""
        response = await self._request(
            "GET", f"/pages/{page_id}", params={"body-format": body_format}
        )
        return response.json()

    async def list_spaces(
        self, keys: list[str] | None = None, limit: int = 25, cursor: str | None = None
    ) -> dict[str, Any]:
        """GET /spaces com paginacao por cursor (cabecalho Link rel=next)."""
        params: dict[str, Any] = {"limit": limit}
        if keys:
            params["keys"] = ",".join(keys)
        if cursor:
            params["cursor"] = cursor
        response = await self._request("GET", "/spaces", params=params)
        payload = response.json()
        return {"results": payload.get("results", []), "next_cursor": _next_cursor(response)}

    async def create_page(
        self, space_id: str, title: str, storage_body: str, parent_id: str | None = None
    ) -> dict[str, Any]:
        """POST /pages publicando a pagina (status current) em formato storage."""
        body: dict[str, Any] = {
            "spaceId": space_id,
            "status": "current",
            "title": title,
            "body": {"representation": "storage", "value": storage_body},
        }
        if parent_id:
            body["parentId"] = parent_id
        response = await self._request("POST", "/pages", json=body)
        return response.json()

    async def update_page(
        self,
        page_id: str,
        title: str,
        storage_body: str,
        version_number: int,
        version_message: str | None = None,
    ) -> dict[str, Any]:
        """PUT /pages/{id}; version_number deve ser a versao atual + 1."""
        version: dict[str, Any] = {"number": version_number}
        if version_message:
            version["message"] = version_message
        body = {
            "id": page_id,
            "status": "current",
            "title": title,
            "body": {"representation": "storage", "value": storage_body},
            "version": version,
        }
        response = await self._request("PUT", f"/pages/{page_id}", json=body)
        return response.json()
