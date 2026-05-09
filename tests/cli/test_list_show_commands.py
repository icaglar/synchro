from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def _bootstrap(tmp_path: Path, monkeypatch) -> Path:
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["new", "concept", "JWT", "--scope", "shared", "--no-editor"])
    runner.invoke(app, ["new", "decision", "Use JWT", "--scope", "shared", "--no-editor"])
    return shared


def test_list_command_shows_both(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    result = runner.invoke(app, ["list", "--scope", "shared"])
    assert result.exit_code == 0, result.stdout
    assert "shared-concept-jwt" in result.stdout
    assert "shared-adr-0001" in result.stdout


def test_list_filter_by_type(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    result = runner.invoke(app, ["list", "--scope", "shared", "--type", "concept"])
    assert "shared-concept-jwt" in result.stdout
    assert "shared-adr-0001" not in result.stdout


def test_show_command_renders_body(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    result = runner.invoke(app, ["show", "shared-concept-jwt", "--scope", "shared"])
    assert result.exit_code == 0
    assert "shared-concept-jwt" in result.stdout
    assert "TODO" in result.stdout


def test_show_missing_returns_error(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    result = runner.invoke(app, ["show", "shared-concept-missing", "--scope", "shared"])
    assert result.exit_code != 0
