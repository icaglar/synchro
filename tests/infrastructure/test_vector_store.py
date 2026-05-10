import pytest
from vault.infrastructure.vector_store import (
    delete_note, get_note_row, open_db, search_vectors, upsert_note,
)

DIM = 384

def _vec(seed: float) -> list[float]:
    return [seed] * DIM

@pytest.fixture
def db(tmp_path):
    return open_db(tmp_path / "vault.db")

def test_open_db_creates_schema(db):
    names = {r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type IN ('table','shadow')"
    ).fetchall()}
    assert "notes" in names
    assert "note_vectors" in names

def test_upsert_and_get(db):
    upsert_note(db, "id1", "/p/a.md", "concept", "shared", "draft", "2026-05-10T00:00:00Z", 1000.0, _vec(0.1))
    row = get_note_row(db, "id1")
    assert row is not None
    assert row["id"] == "id1"
    assert row["note_type"] == "concept"
    assert row["mtime"] == 1000.0

def test_upsert_updates_existing(db):
    upsert_note(db, "id1", "/p/a.md", "concept", "shared", "draft", "2026-05-10T00:00:00Z", 1000.0, _vec(0.1))
    upsert_note(db, "id1", "/p/a.md", "concept", "shared", "validated", "2026-05-10T01:00:00Z", 2000.0, _vec(0.2))
    row = get_note_row(db, "id1")
    assert row["status"] == "validated"
    assert row["mtime"] == 2000.0

def test_delete_note(db):
    upsert_note(db, "id1", "/p/a.md", "concept", "shared", "draft", "2026-05-10T00:00:00Z", 1000.0, _vec(0.1))
    delete_note(db, "id1")
    assert get_note_row(db, "id1") is None

def test_search_returns_nearest(db):
    upsert_note(db, "id1", "/p/a.md", "concept", "shared", "draft", "2026", 1.0, _vec(0.9))
    upsert_note(db, "id2", "/p/b.md", "decision", "shared", "draft", "2026", 2.0, _vec(0.1))
    results = search_vectors(db, _vec(0.9), n=1, note_type=None, scope=None)
    assert len(results) == 1
    assert results[0]["id"] == "id1"

def test_search_filter_by_type(db):
    upsert_note(db, "id1", "/p/a.md", "concept", "shared", "draft", "2026", 1.0, _vec(0.5))
    upsert_note(db, "id2", "/p/b.md", "decision", "shared", "draft", "2026", 2.0, _vec(0.5))
    results = search_vectors(db, _vec(0.5), n=5, note_type="concept", scope=None)
    assert all(r["note_type"] == "concept" for r in results)

def test_search_filter_by_scope(db):
    upsert_note(db, "id1", "/p/a.md", "concept", "shared", "draft", "2026", 1.0, _vec(0.5))
    upsert_note(db, "id2", "/p/b.md", "concept", "myrepo", "draft", "2026", 2.0, _vec(0.5))
    results = search_vectors(db, _vec(0.5), n=5, note_type=None, scope="shared")
    assert all(r["scope"] == "shared" for r in results)
