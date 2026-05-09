"""Chaos/edge-case tests for CLI input validation boundaries."""

from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def _setup(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    return shared


def test_invalid_scope_fails_fast(tmp_path: Path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["list", "--scope", "universe"])
    assert result.exit_code != 0
    assert "scope" in (result.stdout + (result.stderr or "")).lower()


def test_invalid_type_in_list_exits_2(tmp_path: Path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["list", "--scope", "shared", "--type", "nonsense"])
    assert result.exit_code == 2
    assert "invalid type" in (result.stdout + (result.stderr or "")).lower()


def test_invalid_type_in_new_exits_2(tmp_path: Path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["new", "bogustype", "Title", "--scope", "shared", "--no-editor"])
    assert result.exit_code == 2


def test_corrupt_config_exits_nonzero(tmp_path: Path, monkeypatch):
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    config.write_text("not = valid [ toml !!!\n")
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["list", "--scope", "shared"])
    assert result.exit_code != 0
