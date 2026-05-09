from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def test_new_concept_in_shared(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["new", "concept", "JWT", "--scope", "shared", "--no-editor"])
    assert result.exit_code == 0, result.stdout
    assert "shared-concept-jwt" in result.stdout
    staging = shared / "meta" / "staging"
    files = list(staging.glob("*.md"))
    assert len(files) == 1


def test_new_decision_auto_numbers(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["new", "decision", "First", "--scope", "shared", "--no-editor"])
    result = runner.invoke(app, ["new", "decision", "Second", "--scope", "shared", "--no-editor"])
    assert "shared-adr-0002" in result.stdout


def test_new_invalid_type(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["new", "alien", "X", "--scope", "shared", "--no-editor"])
    assert result.exit_code != 0
