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


def _fake_run(called: list) -> object:
    def _run(cmd, check):
        called.append(cmd)
        return type("R", (), {"returncode": 0})()

    return _run


def test_edit_no_editor_succeeds_without_running_editor(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    called: list[list[str]] = []
    monkeypatch.setattr("subprocess.run", _fake_run(called))
    result = runner.invoke(
        app, ["edit", "shared-concept-jwt", "--scope", "shared", "--no-editor"]
    )
    assert result.exit_code == 0
    assert called == []  # --no-editor must not invoke the editor


def test_edit_invokes_editor(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    called: list[list[str]] = []
    monkeypatch.setattr("subprocess.run", _fake_run(called))
    monkeypatch.setenv("EDITOR", "myedit")
    result = runner.invoke(app, ["edit", "shared-concept-jwt", "--scope", "shared"])
    assert result.exit_code == 0
    assert called and called[0][0] == "myedit"
