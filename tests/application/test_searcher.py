from unittest.mock import MagicMock, patch
import numpy as np
import pytest
from vault.application.searcher import NoteResult, SearchResult, get_note, search_notes
from vault.infrastructure.vector_store import open_db, upsert_note
import vault.application.searcher as searcher_mod

DIM = 384


@pytest.fixture(autouse=True)
def reset_cached_model():
    yield
    searcher_mod._cached_model = None


def _vec(seed: float) -> list[float]:
    return [seed] * DIM


def _mock_model(vec):
    m = MagicMock()
    m.encode.return_value = np.array(vec, dtype="float32")
    return m


@pytest.fixture
def db_with_note(tmp_path):
    db = open_db(tmp_path / "vault.db")
    note = tmp_path / "shared-concept-jwt.md"
    note.write_text(
        "---\nid: shared-concept-jwt\ntype: concept\ntitle: JWT\n"
        "status: validated\ntags:\n  - auth\ncreated_at: '2026-05-10'\n"
        "updated_at: '2026-05-10'\nproject: shared\n"
        "source:\n  type: manual\n  evidence: []\n"
        "schema_version: '1.0'\nrelated: []\n---\n\nJSON Web Token.\n",
        encoding="utf-8",
    )
    upsert_note(
        db, "shared-concept-jwt", str(note), "concept", "shared",
        "validated", "2026-05-10T00:00:00Z", note.stat().st_mtime, _vec(0.9),
    )
    return db, note


def test_search_notes_returns_result(db_with_note):
    db, note = db_with_note
    with patch("vault.application.searcher._get_model", return_value=_mock_model(_vec(0.9))):
        results = search_notes(db=db, query="JWT auth", n_results=5, note_type=None, scope=None)
    assert len(results) == 1
    assert results[0].id == "shared-concept-jwt"
    assert results[0].score > 0


def test_search_notes_stale_flag(db_with_note):
    db, note = db_with_note
    note.write_text(note.read_text(encoding="utf-8") + "\nchanged", encoding="utf-8")
    with patch("vault.application.searcher._get_model", return_value=_mock_model(_vec(0.9))):
        results = search_notes(db=db, query="JWT", n_results=5, note_type=None, scope=None)
    assert results[0].stale is True


def test_search_notes_fresh_not_stale(db_with_note):
    db, note = db_with_note
    with patch("vault.application.searcher._get_model", return_value=_mock_model(_vec(0.9))):
        results = search_notes(db=db, query="JWT", n_results=5, note_type=None, scope=None)
    assert results[0].stale is False


def test_get_note_found(db_with_note):
    db, note = db_with_note
    result = get_note(db=db, note_id="shared-concept-jwt")
    assert isinstance(result, NoteResult)
    assert "JWT" in result.content


def test_get_note_not_found(db_with_note):
    db, _ = db_with_note
    assert get_note(db=db, note_id="does-not-exist") is None
