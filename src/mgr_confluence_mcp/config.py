"""Carregamento e validacao da configuracao do servidor MCP.

Precedencia (maior primeiro): argumento de linha de comando (somente base_url),
variaveis de ambiente CONFLUENCE_*, arquivo de credenciais do usuario.
O token nunca e lido de arquivos do repositorio.
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit

from pydantic import SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_CREDENTIALS_FILE = Path.home() / ".config" / "mgr-confluence" / "credentials"

SYSTEM_CA_BUNDLES = (
    Path("/etc/ssl/certs/ca-certificates.crt"),
    Path("/etc/pki/tls/certs/ca-bundle.crt"),
    Path("/etc/ssl/ca-bundle.pem"),
    Path("/etc/pki/tls/cacert.pem"),
    Path("/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem"),
    Path("/etc/ssl/cert.pem"),
)


class ConfigurationError(Exception):
    """Configuracao ausente ou invalida, com mensagem segura para o usuario."""


def system_ca_bundle(candidates: tuple[Path, ...] = SYSTEM_CA_BUNDLES) -> Path | None:
    """Primeiro arquivo de CAs do sistema operacional encontrado.

    Usar o repositorio de CAs do sistema (como o curl faz) permite acessar o Confluence atraves de
    proxies corporativos de inspecao TLS, cuja CA e instalada no sistema e nao no certifi.
    Caminhos conforme a biblioteca padrao do Go (crypto/x509/root_linux.go).
    """
    return next((path for path in candidates if path.is_file()), None)


def normalize_base_url(value: str) -> str:
    """Reduz a URL informada a 'https://<host>' e exige HTTPS."""
    parts = urlsplit(value.strip())
    if parts.scheme != "https" or not parts.hostname:
        raise ValueError(
            "CONFLUENCE_BASE_URL deve ser uma URL https, ex.: https://empresa.atlassian.net"
        )
    port = f":{parts.port}" if parts.port else ""
    return f"https://{parts.hostname.lower()}{port}"


class Settings(BaseSettings):
    """Credenciais e parametros de acesso ao Confluence Cloud."""

    model_config = SettingsConfigDict(env_prefix="CONFLUENCE_", extra="ignore")

    base_url: str
    email: str
    api_token: SecretStr
    timeout_seconds: float = 30.0
    ca_bundle: Path | None = None

    @field_validator("base_url")
    @classmethod
    def _validate_base_url(cls, value: str) -> str:
        return normalize_base_url(value)

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str) -> str:
        if "@" not in value:
            raise ValueError("CONFLUENCE_EMAIL deve ser o e-mail da conta Atlassian")
        return value.strip()

    @field_validator("ca_bundle")
    @classmethod
    def _validate_ca_bundle(cls, value: Path | None) -> Path | None:
        if value is not None and not value.expanduser().is_file():
            raise ValueError("CONFLUENCE_CA_BUNDLE deve apontar para um arquivo PEM existente")
        return value.expanduser() if value else None

    def trusted_cas(self) -> Path | None:
        """Arquivo de CAs a confiar: o configurado ou o do sistema; None usa o certifi."""
        return self.ca_bundle or system_ca_bundle()

    @property
    def host(self) -> str:
        """Host configurado, usado para validar URLs de paginas recebidas."""
        return urlsplit(self.base_url).hostname or ""


def load_settings(
    base_url: str | None = None,
    credentials_file: Path = DEFAULT_CREDENTIALS_FILE,
) -> Settings:
    """Carrega as configuracoes sem nunca expor o token em mensagens de erro."""
    overrides = {"base_url": base_url} if base_url else {}
    env_file = credentials_file if credentials_file.is_file() else None
    try:
        return Settings(_env_file=env_file, **overrides)
    except ValidationError as error:
        fields = ", ".join(
            f"CONFLUENCE_{str(item['loc'][0]).upper()}: {item['msg']}" for item in error.errors()
        )
        raise ConfigurationError(
            f"Configuracao invalida ou ausente ({fields}). Defina as variaveis de ambiente "
            f"ou execute 'mgr-confluence credentials' para criar {credentials_file}."
        ) from None
