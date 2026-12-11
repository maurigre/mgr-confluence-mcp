import json
import sys
import tomllib
from dataclasses import replace
from pathlib import Path

import pytest

from mgr_confluence_mcp.installer import CLIENTS, InitOptions, run_init, server_command


@pytest.fixture
def options(tmp_path):
    return InitOptions(
        target=tmp_path,
        clients=CLIENTS,
        base_url="https://empresa.atlassian.net",
        page_id="123",
        responsible="Ana",
        spec_tool="auto",
        source="local",
        package=None,
        force=False,
    )


def test_should_generate_all_client_configs_skills_and_project_config(options, tmp_path):
    run_init(options)
    expected_command = str(Path(sys.executable).parent / "mgr-confluence-mcp")
    expected_args = ["--base-url", "https://empresa.atlassian.net"]
    claude = json.loads((tmp_path / ".mcp.json").read_text())["mcpServers"]["mgr-confluence"]
    antigravity = json.loads((tmp_path / ".agents/mcp_config.json").read_text())
    copilot = json.loads((tmp_path / ".vscode/mcp.json").read_text())["servers"]["mgr-confluence"]
    codex = tomllib.loads((tmp_path / ".codex/config.toml").read_text())
    assert claude == {"command": expected_command, "args": expected_args}
    assert antigravity["mcpServers"]["mgr-confluence"]["command"] == expected_command
    assert copilot["type"] == "stdio"
    assert codex["mcp_servers"]["mgr-confluence"]["args"] == expected_args
    assert "CONFLUENCE_API_TOKEN" in codex["mcp_servers"]["mgr-confluence"]["env_vars"]
    for skills_dir in (".claude/skills", ".agents/skills", ".github/skills"):
        assert (tmp_path / skills_dir / "mgr-task-planner" / "SKILL.md").is_file()
    project = json.loads((tmp_path / ".mgr-task.json").read_text())
    assert project["confluence"]["page_id"] == "123"
    assert project["task"]["default_responsible"] == "Ana"


def test_should_never_write_token_to_repository_files(options, tmp_path, monkeypatch):
    monkeypatch.setenv("CONFLUENCE_API_TOKEN", "super-secret-value")
    run_init(options)
    for path in tmp_path.rglob("*"):
        if path.is_file():
            assert "super-secret-value" not in path.read_text(encoding="utf-8")


def test_should_preserve_other_servers_when_merging_json_configs(options, tmp_path):
    (tmp_path / ".mcp.json").write_text(json.dumps({"mcpServers": {"other": {"command": "x"}}}))
    run_init(replace(options, clients=("claude",)))
    servers = json.loads((tmp_path / ".mcp.json").read_text())["mcpServers"]
    assert set(servers) == {"other", "mgr-confluence"}


def test_should_keep_existing_entry_without_force(options, tmp_path):
    (tmp_path / ".mcp.json").write_text(
        json.dumps({"mcpServers": {"mgr-confluence": {"command": "custom"}}})
    )
    report = run_init(replace(options, clients=("claude",)))
    servers = json.loads((tmp_path / ".mcp.json").read_text())["mcpServers"]
    assert servers["mgr-confluence"] == {"command": "custom"}
    assert any("mantido" in line for line in report)


def test_should_replace_codex_table_with_force_preserving_other_tables(options, tmp_path):
    codex = tmp_path / ".codex" / "config.toml"
    codex.parent.mkdir()
    codex.write_text(
        'model = "x"\n\n'
        "[mcp_servers.mgr-confluence]\n"
        'command = "old"\n\n'
        "[mcp_servers.mgr-confluence.env]\n"
        'A = "1"\n\n'
        "[mcp_servers.other]\n"
        'command = "keep"\n'
    )
    run_init(replace(options, clients=("codex",), force=True))
    data = tomllib.loads(codex.read_text())
    assert data["model"] == "x"
    assert data["mcp_servers"]["other"] == {"command": "keep"}
    assert data["mcp_servers"]["mgr-confluence"]["command"] != "old"
    assert "env" not in data["mcp_servers"]["mgr-confluence"]


def test_should_be_idempotent_when_run_twice(options, tmp_path):
    run_init(options)
    first = (tmp_path / ".codex/config.toml").read_text()
    run_init(options)
    assert (tmp_path / ".codex/config.toml").read_text() == first


def test_should_install_skill_only_for_selected_clients(options, tmp_path):
    run_init(replace(options, clients=("copilot",)))
    assert (tmp_path / ".github/skills/mgr-task-planner/SKILL.md").is_file()
    assert not (tmp_path / ".claude").exists()
    assert not (tmp_path / ".mcp.json").exists()


def test_should_build_uvx_command_for_git_source(options):
    command, args = server_command(
        replace(options, source="git", package="git+https://github.com/u/r.git@v1")
    )
    assert command == "uvx"
    assert args[:3] == ["--from", "git+https://github.com/u/r.git@v1", "mgr-confluence-mcp"]


def test_should_build_uvx_command_for_pypi_source(options):
    command, args = server_command(replace(options, source="pypi", package="pkg==1.0"))
    assert (command, args[0]) == ("uvx", "pkg==1.0")


def test_should_require_package_for_remote_sources(options):
    with pytest.raises(ValueError, match="--package"):
        server_command(replace(options, source="git"))


def test_should_reject_unknown_client(options):
    with pytest.raises(ValueError, match="cursorx"):
        run_init(replace(options, clients=("cursorx",)))


def test_should_reject_missing_target_directory(options, tmp_path):
    with pytest.raises(ValueError, match="inexistente"):
        run_init(replace(options, target=tmp_path / "nao-existe"))


@pytest.mark.parametrize("spec_tool", ["auto", "speckit", "openspec", "mgr-method", "none"])
def test_should_record_supported_spec_tool_in_project_config(options, spec_tool):
    run_init(replace(options, spec_tool=spec_tool))
    config = json.loads((options.target / ".mgr-task.json").read_text())
    assert config["spec_tool"] == spec_tool


def test_should_reject_unknown_spec_tool(options):
    with pytest.raises(ValueError, match="mgr-metodo"):
        run_init(replace(options, spec_tool="mgr-metodo"))
