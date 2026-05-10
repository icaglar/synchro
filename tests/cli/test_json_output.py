import json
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
    runner.invoke(app, ["new", "concept", "JWT", "--scope", "shared", "--no-editor"])
    return shared


def test_list_json_emits_array(tmp_path: Path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["list", "--scope", "shared", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)
    assert data[0]["id"] == "shared-concept-jwt"


def test_show_json_emits_object(tmp_path: Path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["show", "shared-concept-jwt", "--scope", "shared", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["metadata"]["id"] == "shared-concept-jwt"
    assert "body" in data


def test_where_json(tmp_path: Path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["where", "--scope", "shared", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "shared" in data
    assert "active_scope" in data
