"""CLI 'mgr-confluence': instala a configuracao em um repositorio e grava credenciais."""

from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

from mgr_confluence_mcp.config import DEFAULT_CREDENTIALS_FILE, normalize_base_url
from mgr_confluence_mcp.installer import CLIENTS, SOURCES, InitOptions, run_init


def write_credentials(path: Path, base_url: str, email: str, token: str) -> None:
    """Grava o arquivo KEY=VALUE com permissao 600 (somente o dono le)."""
    if not token.strip():
        raise ValueError("O API token nao pode ser vazio")
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    content = (
        f"CONFLUENCE_BASE_URL={normalize_base_url(base_url)}\n"
        f"CONFLUENCE_EMAIL={email.strip()}\n"
        f"CONFLUENCE_API_TOKEN={token.strip()}\n"
    )
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(content)
    os.chmod(path, 0o600)


def _cmd_credentials(args: argparse.Namespace) -> None:
    base_url = args.base_url or input("URL do Confluence (https://empresa.atlassian.net): ")
    email = args.email or input("E-mail da conta Atlassian: ")
    token = getpass.getpass("API token (nao sera exibido): ")
    write_credentials(args.file, base_url, email, token)
    print(f"Credenciais gravadas em {args.file} (permissao 600).")


def _cmd_init(args: argparse.Namespace) -> None:
    options = InitOptions(
        target=args.target.resolve(),
        clients=tuple(c.strip() for c in args.clients.split(",") if c.strip()),
        base_url=normalize_base_url(args.base_url),
        page_id=args.page_id,
        responsible=args.responsible,
        spec_tool=args.spec_tool,
        source=args.source,
        package=args.package,
        force=args.force,
    )
    for line in run_init(options):
        print(line)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mgr-confluence", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Gera config do MCP e a skill no repositorio")
    init.add_argument("--target", type=Path, default=Path.cwd(), help="Raiz do repositorio")
    init.add_argument("--clients", default=",".join(CLIENTS), help=f"Lista: {','.join(CLIENTS)}")
    init.add_argument("--base-url", required=True, help="https://empresa.atlassian.net")
    init.add_argument("--page-id", help="ID da pagina unica de tarefas")
    init.add_argument("--responsible", help="Responsavel padrao no titulo das tarefas")
    init.add_argument(
        "--spec-tool", choices=("auto", "speckit", "openspec", "none"), default="auto"
    )
    init.add_argument("--source", choices=SOURCES, default="local")
    init.add_argument("--package", help="git: git+https://...; pypi: nome==versao")
    init.add_argument("--force", action="store_true", help="Sobrescreve entradas existentes")
    init.set_defaults(handler=_cmd_init)

    creds = sub.add_parser("credentials", help="Grava credenciais fora do repositorio")
    creds.add_argument("--file", type=Path, default=DEFAULT_CREDENTIALS_FILE)
    creds.add_argument("--base-url")
    creds.add_argument("--email")
    creds.set_defaults(handler=_cmd_credentials)
    return parser


def main(argv: list[str] | None = None) -> None:
    """Ponto de entrada da CLI."""
    args = _parser().parse_args(argv)
    try:
        args.handler(args)
    except ValueError as error:
        print(f"mgr-confluence: {error}", file=sys.stderr)
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
