from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def test_where_prints_shared_path(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["where", "--scope", "shared"])
    assert result.exit_code == 0
    assert str(shared) in result.stdout


def test_where_prints_no_project_when_absent(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["where", "--scope", "shared"])
    assert "project: <none>" in result.stdout.lower() or "none" in result.stdout.lower()
