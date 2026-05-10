from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app
from vault.infrastructure.filesystem import vault_root_marker

runner = CliRunner()


def test_init_shared_command(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    result = runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    assert result.exit_code == 0, result.stdout
    assert (shared / vault_root_marker()).exists()
    assert config.exists()


def test_init_project_command(tmp_path: Path, monkeypatch):
    repo = tmp_path / "myrepo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    result = runner.invoke(app, ["init", "--project", "--name", "myrepo"])
    assert result.exit_code == 0, result.stdout
    assert (repo / ".vault" / vault_root_marker()).exists()


def test_init_requires_one_of_shared_or_project():
    result = runner.invoke(app, ["init"])
    assert result.exit_code != 0
    assert "must specify" in result.stdout.lower() or "must specify" in (result.stderr or "")
