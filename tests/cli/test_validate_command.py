from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app
from vault.infrastructure.filesystem import VaultLayout, write_note_file

runner = CliRunner()


def _setup(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    return shared


def test_validate_all_passes_for_clean_vault(tmp_path: Path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["validate", "--all", "--scope", "shared"])
    assert result.exit_code == 0


def test_validate_all_fails_when_invalid_note_present(tmp_path: Path, monkeypatch):
    shared = _setup(tmp_path, monkeypatch)
    bad = {
        "id": "shared-concept-jwt",
        "type": "concept",
        "title": "JWT",
        "status": "validated",
        "tags": [],
        "created_at": "2026-05-09",
        "updated_at": "2026-05-09",
        "project": "shared",
        "source": {"type": "manual", "evidence": []},
        "schema_version": "1.0",
        "related": [],
        "made_up": "x",  # rejected by extra=forbid
    }
    write_note_file(shared / "concepts" / "jwt.md", bad, "body")
    result = runner.invoke(app, ["validate", "--all", "--scope", "shared"])
    assert result.exit_code != 0
    assert "made_up" in result.stdout or "made_up" in (result.stderr or "")
