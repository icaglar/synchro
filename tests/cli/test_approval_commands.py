from pathlib import Path

import pytest
from typer.testing import CliRunner

from vault.cli.main import app
from vault.infrastructure.filesystem import read_note_file

runner = CliRunner()


@pytest.fixture
def vault_env(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    runner.invoke(app, ["new", "concept", "Test", "--scope", "shared", "--no-editor"])
    return shared


def test_propose_command(vault_env):
    result = runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    assert result.exit_code == 0
    assert "Proposed: shared-concept-test" in result.output
    nf = read_note_file(next((vault_env / "meta" / "staging").glob("*.md")))
    assert nf.metadata["status"] == "proposed"


def test_propose_wrong_status_exits_1(vault_env):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    result = runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    assert result.exit_code == 1
    assert "cannot propose" in result.output


def test_approve_command(vault_env):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    result = runner.invoke(app, ["approve", "shared-concept-test", "--scope", "shared"])
    assert result.exit_code == 0
    assert "Approved: shared-concept-test" in result.output
    assert list((vault_env / "concepts").glob("*.md"))


def test_reject_command_with_reason(vault_env):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    result = runner.invoke(
        app,
        ["reject", "shared-concept-test", "--scope", "shared", "--reason", "Needs work"],
    )
    assert result.exit_code == 0
    assert "Rejected: shared-concept-test" in result.output
    nf = read_note_file(next((vault_env / "meta" / "staging").glob("*.md")))
    assert "Needs work" in nf.body


def test_deprecate_command(vault_env):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    runner.invoke(app, ["approve", "shared-concept-test", "--scope", "shared"])
    result = runner.invoke(app, ["deprecate", "shared-concept-test", "--scope", "shared"])
    assert result.exit_code == 0
    assert "Deprecated: shared-concept-test" in result.output
    nf = read_note_file(next((vault_env / "concepts").glob("*.md")))
    assert nf.metadata["status"] == "deprecated"


def test_deprecate_with_reason(vault_env):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    runner.invoke(app, ["approve", "shared-concept-test", "--scope", "shared"])
    result = runner.invoke(
        app,
        ["deprecate", "shared-concept-test", "--scope", "shared", "--reason", "Outdated"],
    )
    assert result.exit_code == 0
    assert "Deprecated: shared-concept-test" in result.output
    nf = read_note_file(next((vault_env / "concepts").glob("*.md")))
    assert "Outdated" in nf.body


def test_review_command_delegates_to_reviewer(vault_env, monkeypatch):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    import vault.cli.main as main_mod
    calls = []

    def fake_review(resolved, note_id):
        calls.append(note_id)

    monkeypatch.setattr(main_mod, "_review", fake_review)
    result = runner.invoke(app, ["review", "shared-concept-test", "--scope", "shared"])
    assert result.exit_code == 0
    assert calls == ["shared-concept-test"]
