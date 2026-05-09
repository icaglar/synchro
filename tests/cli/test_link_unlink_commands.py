from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def _bootstrap(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["new", "concept", "JWT", "--scope", "shared", "--no-editor"])
    runner.invoke(app, ["new", "pattern", "Token Rotation", "--scope", "shared", "--no-editor"])


def test_link_command(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    result = runner.invoke(
        app,
        ["link", "shared-concept-jwt", "shared-pattern-token-rotation", "--scope", "shared"],
    )
    assert result.exit_code == 0
    show = runner.invoke(app, ["show", "shared-concept-jwt", "--scope", "shared"])
    assert "shared-pattern-token-rotation" in show.stdout


def test_unlink_command(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    runner.invoke(
        app,
        ["link", "shared-concept-jwt", "shared-pattern-token-rotation", "--scope", "shared"],
    )
    result = runner.invoke(
        app,
        ["unlink", "shared-concept-jwt", "shared-pattern-token-rotation", "--scope", "shared"],
    )
    assert result.exit_code == 0
    show = runner.invoke(app, ["show", "shared-concept-jwt", "--scope", "shared"])
    assert "shared-pattern-token-rotation" not in show.stdout
