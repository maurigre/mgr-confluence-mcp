import json
import stat

import pytest

from mgr_confluence_mcp.cli import main, write_credentials
from mgr_confluence_mcp.config import load_settings


def test_should_write_credentials_readable_only_by_owner(tmp_path):
    path = tmp_path / "cfg" / "credentials"
    write_credentials(path, "https://Empresa.atlassian.net/wiki", "dev@empresa.com", " abc ")
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    settings = load_settings(credentials_file=path)
    assert settings.base_url == "https://empresa.atlassian.net"
    assert settings.api_token.get_secret_value() == "abc"


def test_should_reject_empty_token(tmp_path):
    with pytest.raises(ValueError, match="token"):
        write_credentials(tmp_path / "c", "https://e.atlassian.net", "a@b.c", "  ")


def test_should_run_init_from_command_line(tmp_path, capsys):
    main(
        [
            "init",
            "--target",
            str(tmp_path),
            "--clients",
            "claude",
            "--base-url",
            "https://empresa.atlassian.net",
        ]
    )
    assert (tmp_path / ".mcp.json").is_file()
    assert "gravado" in capsys.readouterr().out


def test_should_exit_with_error_for_invalid_base_url(tmp_path, capsys):
    with pytest.raises(SystemExit) as error:
        main(["init", "--target", str(tmp_path), "--base-url", "http://inseguro"])
    assert error.value.code == 2
    assert "https" in capsys.readouterr().err


def test_should_accept_mgr_method_as_spec_tool_from_command_line(tmp_path):
    main(
        [
            "init",
            "--target",
            str(tmp_path),
            "--clients",
            "claude",
            "--base-url",
            "https://empresa.atlassian.net",
            "--spec-tool",
            "mgr-method",
        ]
    )
    config = json.loads((tmp_path / ".mgr-task.json").read_text())
    assert config["spec_tool"] == "mgr-method"
