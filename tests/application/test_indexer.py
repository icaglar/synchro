from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from vault.application.indexer import IndexResult, index_vault
from vault.infrastructure.vector_store import get_note_row, open_db

DIM = 384
FIXED_VEC = np.array([0.5] * DIM, dtype="float32")


def _mock_model():
    m = MagicMock()
    m.encode.return_value = FIXED_VEC
    return m


@pytest.fixture
def vault(tmp_path):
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
        "schema_version: '1.0'\nrelated: []\n---\n\n## Definition\n\nJWT.\n",
        encoding="utf-8",
    )
    return root


@pytest.fixture
def db(tmp_path):
    return open_db(tmp_path / "vault.db")


def test_index_vault_indexes_note(vault, db):
    with patch("vault.application.indexer.SentenceTransformer", return_value=_mock_model()):
        result = index_vault(roots=[vault], db=db, force=False)
    assert result.indexed == 1
    assert result.skipped == 0
    assert get_note_row(db, "shared-concept-jwt") is not None


def test_index_vault_skips_unchanged(vault, db):
    with patch("vault.application.indexer.SentenceTransformer", return_value=_mock_model()):
        index_vault(roots=[vault], db=db, force=False)
        result = index_vault(roots=[vault], db=db, force=False)
    assert result.indexed == 0
    assert result.skipped == 1


def test_index_vault_force_reindexes(vault, db):
    with patch("vault.application.indexer.SentenceTransformer", return_value=_mock_model()):
        index_vault(roots=[vault], db=db, force=False)
        result = index_vault(roots=[vault], db=db, force=True)
    assert result.indexed == 1


def test_index_vault_removes_deleted(vault, db):
    with patch("vault.application.indexer.SentenceTransformer", return_value=_mock_model()):
        index_vault(roots=[vault], db=db, force=False)
    (vault / "concepts" / "shared-concept-jwt.md").unlink()
    with patch("vault.application.indexer.SentenceTransformer", return_value=_mock_model()):
        result = index_vault(roots=[vault], db=db, force=False)
    assert result.removed == 1
    assert get_note_row(db, "shared-concept-jwt") is None
