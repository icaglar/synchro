from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()
FIXED_VEC = np.array([0.5] * 384, dtype="float32")


def _mock_model():
    m = MagicMock()
    m.encode.return_value = FIXED_VEC
    return m


@pytest.fixture
def vault_env(tmp_path):
    root = tmp_path / "vault"
    (root / "concepts").mkdir(parents=True)
    (root / "meta" / "staging").mkdir(parents=True)
    (root / ".vault-root").touch()
    note = root / "concepts" / "shared-concept-jwt.md"
    note.write_text(
        "---\nid: shared-concept-jwt\ntype: concept\ntitle: JWT\n"
        "status: draft\ntags: [auth]\ncreated_at: '2026-05-10'\n"
        "updated_at: '2026-05-10'\nproject: shared\n"
        "source:\n  type: manual\n  evidence: []\n"
        "schema_version: '1.0'\nrelated: []\n---\n\nJWT.\n",
        encoding="utf-8",
    )
    config = tmp_path / "config.toml"
    config.write_text(f'shared_path = "{root}"\n', encoding="utf-8")
    return root, config


def test_vault_index_prints_summary(vault_env):
    root, config = vault_env
    with (
        patch("vault.application.indexer.SentenceTransformer", return_value=_mock_model()),
        patch.dict("os.environ", {"VAULT_CONFIG_PATH": str(config)}),
    ):
        result = runner.invoke(app, ["index", "--scope", "shared"])
    assert result.exit_code == 0
    assert "indexed 1" in result.output


def test_vault_index_skips_on_second_run(vault_env):
    root, config = vault_env
    with (
        patch("vault.application.indexer.SentenceTransformer", return_value=_mock_model()),
        patch.dict("os.environ", {"VAULT_CONFIG_PATH": str(config)}),
    ):
        runner.invoke(app, ["index", "--scope", "shared"])
        result = runner.invoke(app, ["index", "--scope", "shared"])
    assert result.exit_code == 0
    assert "skipped 1" in result.output


def test_vault_index_invalid_scope(vault_env):
    root, config = vault_env
    with patch.dict("os.environ", {"VAULT_CONFIG_PATH": str(config)}):
        result = runner.invoke(app, ["index", "--scope", "foo"])
    assert result.exit_code == 2
    assert "invalid scope" in result.output
