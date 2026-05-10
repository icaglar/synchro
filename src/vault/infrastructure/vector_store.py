import sqlite3
import struct
from pathlib import Path

import sqlite_vec

EMBEDDING_DIM = 384

_SEARCH_OVERFETCH_RATIO = 4
_SEARCH_MAX_K = 100


def _serialize_f32(embedding: list[float]) -> bytes:
    if len(embedding) != EMBEDDING_DIM:
        raise ValueError(
            f"embedding must be {EMBEDDING_DIM}-dimensional, got {len(embedding)}"
        )
    return struct.pack(f"{EMBEDDING_DIM}f", *embedding)


def open_db(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id         TEXT PRIMARY KEY,
            vec_rowid  INTEGER,
            path       TEXT NOT NULL,
            note_type  TEXT NOT NULL,
            scope      TEXT NOT NULL,
            status     TEXT NOT NULL,
            indexed_at TEXT NOT NULL,
            mtime      REAL NOT NULL
        )
    """)
    conn.execute(f"""
        CREATE VIRTUAL TABLE IF NOT EXISTS note_vectors USING vec0(
            embedding FLOAT[{EMBEDDING_DIM}]
        )
    """)
    conn.commit()
    return conn


def upsert_note(
    conn: sqlite3.Connection,
    note_id: str,
    path: str,
    note_type: str,
    scope: str,
    status: str,
    indexed_at: str,
    mtime: float,
    embedding: list[float],
) -> None:
    vec_bytes = _serialize_f32(embedding)
    with conn:
        existing = conn.execute(
            "SELECT vec_rowid FROM notes WHERE id = ?", (note_id,)
        ).fetchone()

        if existing and existing[0] is not None:
            conn.execute(
                "UPDATE note_vectors SET embedding = ? WHERE rowid = ?",
                (vec_bytes, existing[0]),
            )
            conn.execute(
                "UPDATE notes SET path=?, note_type=?, scope=?, status=?,"
                " indexed_at=?, mtime=? WHERE id=?",
                (path, note_type, scope, status, indexed_at, mtime, note_id),
            )
        else:
            cursor = conn.execute(
                "INSERT INTO note_vectors(embedding) VALUES (?)", (vec_bytes,)
            )
            vec_rowid = cursor.lastrowid
            conn.execute(
                """INSERT OR REPLACE INTO notes
                   (id, vec_rowid, path, note_type, scope, status, indexed_at, mtime)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (note_id, vec_rowid, path, note_type, scope, status, indexed_at, mtime),
            )


def delete_note(conn: sqlite3.Connection, note_id: str) -> None:
    with conn:
        row = conn.execute(
            "SELECT vec_rowid FROM notes WHERE id = ?", (note_id,)
        ).fetchone()
        if row and row[0] is not None:
            conn.execute("DELETE FROM note_vectors WHERE rowid = ?", (row[0],))
        conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))


def get_note_row(conn: sqlite3.Connection, note_id: str) -> dict | None:
    row = conn.execute(
        "SELECT id, path, note_type, scope, status, mtime FROM notes WHERE id = ?",
        (note_id,),
    ).fetchone()
    if row is None:
        return None
    return {"id": row[0], "path": row[1], "note_type": row[2],
            "scope": row[3], "status": row[4], "mtime": row[5]}


def search_vectors(
    conn: sqlite3.Connection,
    query_embedding: list[float],
    n: int,
    note_type: str | None,
    scope: str | None,
) -> list[dict]:
    vec_bytes = _serialize_f32(query_embedding)
    k = min(n * _SEARCH_OVERFETCH_RATIO, _SEARCH_MAX_K)
    rows = conn.execute(
        "SELECT rowid, distance FROM note_vectors"
        " WHERE embedding MATCH ? AND k = ? ORDER BY distance",
        (vec_bytes, k),
    ).fetchall()

    results: list[dict] = []
    for rowid, distance in rows:
        meta = conn.execute(
            "SELECT id, path, note_type, scope, status, mtime FROM notes WHERE vec_rowid = ?",
            (rowid,),
        ).fetchone()
        if meta is None:
            continue
        note_id, path, nt, sc, st, mt = meta
        if note_type and nt != note_type:
            continue
        if scope and sc != scope:
            continue
        results.append({"id": note_id, "path": path, "note_type": nt,
                        "scope": sc, "status": st, "mtime": mt, "distance": distance})
        if len(results) >= n:
            break
    return results
