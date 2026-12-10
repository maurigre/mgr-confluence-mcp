import pytest

from mgr_confluence_mcp.config import (
    ConfigurationError,
    load_settings,
    normalize_base_url,
    system_ca_bundle,
)


def test_should_normalize_base_url_to_scheme_and_host():
    assert normalize_base_url(" https://Empresa.atlassian.net/wiki/home ") == (
        "https://empresa.atlassian.net"
    )


def test_should_reject_base_url_without_https():
    with pytest.raises(ValueError, match="https"):
        normalize_base_url("http://empresa.atlassian.net")


def test_should_load_settings_from_credentials_file(tmp_path):
    credentials = tmp_path / "credentials"
    credentials.write_text(
        "CONFLUENCE_BASE_URL=https://empresa.atlassian.net\n"
        "CONFLUENCE_EMAIL=dev@empresa.com\n"
        "CONFLUENCE_API_TOKEN=abc\n"
    )
    settings = load_settings(credentials_file=credentials)
    assert settings.host == "empresa.atlassian.net"
    assert settings.api_token.get_secret_value() == "abc"


def test_should_prefer_environment_over_credentials_file(tmp_path, monkeypatch):
    credentials = tmp_path / "credentials"
    credentials.write_text(
        "CONFLUENCE_BASE_URL=https://a.atlassian.net\n"
        "CONFLUENCE_EMAIL=file@empresa.com\n"
        "CONFLUENCE_API_TOKEN=file\n"
    )
    monkeypatch.setenv("CONFLUENCE_EMAIL", "env@empresa.com")
    settings = load_settings(credentials_file=credentials)
    assert settings.email == "env@empresa.com"


def test_should_prefer_base_url_argument_over_other_sources(tmp_path, monkeypatch):
    monkeypatch.setenv("CONFLUENCE_BASE_URL", "https://env.atlassian.net")
    monkeypatch.setenv("CONFLUENCE_EMAIL", "dev@empresa.com")
    monkeypatch.setenv("CONFLUENCE_API_TOKEN", "abc")
    settings = load_settings("https://arg.atlassian.net", tmp_path / "missing")
    assert settings.base_url == "https://arg.atlassian.net"


def test_should_fail_without_exposing_token_when_configuration_is_incomplete(tmp_path, monkeypatch):
    monkeypatch.setenv("CONFLUENCE_API_TOKEN", "super-secret-value")
    with pytest.raises(ConfigurationError) as error:
        load_settings(credentials_file=tmp_path / "missing")
    assert "CONFLUENCE_EMAIL" in str(error.value)
    assert "super-secret-value" not in str(error.value)


def test_should_reject_email_without_at_sign(monkeypatch, tmp_path):
    monkeypatch.setenv("CONFLUENCE_BASE_URL", "https://empresa.atlassian.net")
    monkeypatch.setenv("CONFLUENCE_EMAIL", "invalido")
    monkeypatch.setenv("CONFLUENCE_API_TOKEN", "abc")
    with pytest.raises(ConfigurationError, match="CONFLUENCE_EMAIL"):
        load_settings(credentials_file=tmp_path / "missing")


def _write_credentials(path, extra=""):
    path.write_text(
        "CONFLUENCE_BASE_URL=https://empresa.atlassian.net\n"
        "CONFLUENCE_EMAIL=dev@empresa.com\n"
        "CONFLUENCE_API_TOKEN=abc\n" + extra
    )
    return path


def test_should_prefer_configured_ca_bundle_over_system_bundle(tmp_path):
    bundle = tmp_path / "empresa-ca.pem"
    bundle.write_text("pem")
    credentials = _write_credentials(tmp_path / "credentials", f"CONFLUENCE_CA_BUNDLE={bundle}\n")
    assert load_settings(credentials_file=credentials).trusted_cas() == bundle


def test_should_reject_missing_ca_bundle_file(tmp_path):
    credentials = _write_credentials(
        tmp_path / "credentials", f"CONFLUENCE_CA_BUNDLE={tmp_path / 'ausente.pem'}\n"
    )
    with pytest.raises(ConfigurationError, match="CONFLUENCE_CA_BUNDLE"):
        load_settings(credentials_file=credentials)


def test_should_pick_first_existing_system_ca_bundle(tmp_path):
    existing = tmp_path / "ca-bundle.crt"
    existing.write_text("pem")
    assert system_ca_bundle((tmp_path / "ausente.crt", existing)) == existing


def test_should_return_none_when_no_system_ca_bundle_exists(tmp_path):
    assert system_ca_bundle((tmp_path / "ausente.crt",)) is None
