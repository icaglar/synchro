from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def test_promote_command(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["new", "concept", "JWT", "--scope", "shared", "--no-editor"])
    result = runner.invoke(app, ["promote", "shared-concept-jwt", "--scope", "shared"])
    assert result.exit_code == 0
    assert list((shared / "concepts").glob("*.md"))
    staging_files = list((shared / "meta" / "staging").glob("*.md"))
    assert staging_files == []
