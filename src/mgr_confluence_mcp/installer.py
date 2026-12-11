"""Geracao da configuracao do MCP e da skill no repositorio da aplicacao.

Formatos por cliente (documentacao oficial de cada um):
- Claude Code: .mcp.json (mcpServers) e .claude/skills/
- Codex: .codex/config.toml ([mcp_servers.<nome>]) e .agents/skills/
- Antigravity: .agents/mcp_config.json (mcpServers) e .agents/skills/
- Copilot (VS Code): .vscode/mcp.json (servers) e .github/skills/
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import tomllib
from dataclasses import dataclass
from importlib.resources import as_file, files
from pathlib import Path
from typing import Any

SERVER_NAME = "mgr-confluence"
SKILL_NAME = "mgr-task-planner"
PROJECT_CONFIG_FILE = ".mgr-task.json"
CLIENTS = ("claude", "codex", "antigravity", "copilot")
SOURCES = ("local", "git", "pypi")
SPEC_TOOLS = ("auto", "speckit", "openspec", "mgr-method", "none")
FORWARDED_ENV = (
    "CONFLUENCE_BASE_URL",
    "CONFLUENCE_EMAIL",
    "CONFLUENCE_API_TOKEN",
    "CONFLUENCE_CA_BUNDLE",
)

_SKILL_DIRS = {
    "claude": ".claude/skills",
    "codex": ".agents/skills",
    "antigravity": ".agents/skills",
    "copilot": ".github/skills",
}


@dataclass(frozen=True)
class InitOptions:
    """Parametros do comando init."""

    target: Path
    clients: tuple[str, ...]
    base_url: str
    page_id: str | None
    responsible: str | None
    spec_tool: str
    source: str
    package: str | None
    force: bool


def server_command(options: InitOptions) -> tuple[str, list[str]]:
    """Comando que cada cliente executa para iniciar o servidor."""
    args = ["--base-url", options.base_url]
    if options.source == "local":
        executable = Path(sys.executable).parent / "mgr-confluence-mcp"
        return str(executable), args
    if not options.package:
        raise ValueError("--package e obrigatorio para source git ou pypi")
    if options.source == "git":
        return "uvx", ["--from", options.package, "mgr-confluence-mcp", *args]
    return "uvx", [options.package, *args]


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    content = path.read_text(encoding="utf-8").strip()
    return json.loads(content) if content else {}


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _merge_json_server(path: Path, root_key: str, entry: dict[str, Any], force: bool) -> str:
    data = _load_json(path)
    servers = data.setdefault(root_key, {})
    if SERVER_NAME in servers and not force:
        return f"mantido (ja existe, use --force): {path}"
    servers[SERVER_NAME] = entry
    _write_json(path, data)
    return f"gravado: {path}"


def _codex_block(command: str, args: list[str]) -> str:
    return (
        f"[mcp_servers.{SERVER_NAME}]\n"
        f"command = {json.dumps(command)}\n"
        f"args = {json.dumps(args)}\n"
        f"env_vars = {json.dumps(list(FORWARDED_ENV))}\n"
    )


def _remove_toml_table(content: str, table: str) -> str:
    lines = content.splitlines(keepends=True)
    header = re.compile(rf"^\s*\[{re.escape(table)}\]\s*$")
    child = re.compile(rf"^\s*\[{re.escape(table)}\.")
    result: list[str] = []
    skipping = False
    for line in lines:
        if header.match(line) or child.match(line):
            skipping = True
            continue
        if skipping and line.lstrip().startswith("["):
            skipping = False
        if not skipping:
            result.append(line)
    return "".join(result)


def _merge_codex(path: Path, command: str, args: list[str], force: bool) -> str:
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    existing = tomllib.loads(content).get("mcp_servers", {})
    if SERVER_NAME in existing:
        if not force:
            return f"mantido (ja existe, use --force): {path}"
        content = _remove_toml_table(content, f"mcp_servers.{SERVER_NAME}")
    separator = "\n" if content and not content.endswith("\n\n") else ""
    updated = f"{content}{separator}{_codex_block(command, args)}"
    tomllib.loads(updated)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(updated, encoding="utf-8")
    return f"gravado: {path}"


def _write_client_config(client: str, options: InitOptions) -> str:
    command, args = server_command(options)
    target = options.target
    if client == "claude":
        entry = {"command": command, "args": args}
        return _merge_json_server(target / ".mcp.json", "mcpServers", entry, options.force)
    if client == "antigravity":
        entry = {"command": command, "args": args}
        path = target / ".agents" / "mcp_config.json"
        return _merge_json_server(path, "mcpServers", entry, options.force)
    if client == "copilot":
        entry = {"type": "stdio", "command": command, "args": args}
        path = target / ".vscode" / "mcp.json"
        return _merge_json_server(path, "servers", entry, options.force)
    if client == "codex":
        path = target / ".codex" / "config.toml"
        return _merge_codex(path, command, args, options.force)
    raise ValueError(f"Cliente desconhecido: {client}")


def _install_skill(skills_dir: Path, force: bool) -> str:
    destination = skills_dir / SKILL_NAME
    if destination.exists() and not force:
        return f"mantido (ja existe, use --force): {destination}"
    with as_file(files("mgr_confluence_mcp") / "skills" / SKILL_NAME) as source:
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(source, destination)
    return f"gravado: {destination}"


def _write_project_config(options: InitOptions) -> str:
    path = options.target / PROJECT_CONFIG_FILE
    if path.exists() and not options.force:
        return f"mantido (ja existe, use --force): {path}"
    config = {
        "confluence": {"base_url": options.base_url, "page_id": options.page_id},
        "task": {"default_responsible": options.responsible, "initial_status": "A fazer"},
        "spec_tool": options.spec_tool,
    }
    _write_json(path, config)
    return f"gravado: {path}"


def run_init(options: InitOptions) -> list[str]:
    """Gera todos os arquivos e devolve um relatorio linha a linha."""
    if not options.target.is_dir():
        raise ValueError(f"Diretorio de destino inexistente: {options.target}")
    unknown = set(options.clients) - set(CLIENTS)
    if unknown:
        raise ValueError(f"Clientes desconhecidos: {', '.join(sorted(unknown))}")
    if options.spec_tool not in SPEC_TOOLS:
        raise ValueError(
            f"Ferramenta de especificacao desconhecida: {options.spec_tool} "
            f"(use {', '.join(SPEC_TOOLS)})"
        )
    report = [_write_project_config(options)]
    report += [_write_client_config(client, options) for client in options.clients]
    skill_dirs = dict.fromkeys(_SKILL_DIRS[client] for client in options.clients)
    report += [_install_skill(options.target / d, options.force) for d in skill_dirs]
    return report
