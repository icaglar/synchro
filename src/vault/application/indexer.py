import sqlite3
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from sentence_transformers import SentenceTransformer

from vault.infrastructure.filesystem import read_note_file, walk_vault_files
from vault.infrastructure.vector_store import delete_note, get_note_row, upsert_note

_MODEL_NAME = "all-MiniLM-L6-v2"
_MAX_BODY_CHARS = 1000


@dataclass
class IndexResult:
    indexed: int = 0
    skipped: int = 0
    removed: int = 0


def _embed_text(note_type: str, tags: list[str], title: str, body: str) -> str:
    return f"type: {note_type}\ntags: {', '.join(tags)}\ntitle: {title}\n\n{body[:_MAX_BODY_CHARS]}"


def _remove_stale_notes(db: sqlite3.Connection, seen_ids: set[str]) -> int:
    all_db_ids = {r[0] for r in db.execute("SELECT id FROM notes").fetchall()}
    removed = 0
    for stale_id in all_db_ids - seen_ids:
        delete_note(db, stale_id)
        removed += 1
    return removed


def index_vault(roots: list[Path], db: sqlite3.Connection, force: bool = False) -> IndexResult:
    model = SentenceTransformer(_MODEL_NAME)
    result = IndexResult()
    seen_ids: set[str] = set()

    for root in roots:
        for path in walk_vault_files(root):
            try:
                nf = read_note_file(path)
            except Exception:
                continue
            note_id = str(nf.metadata.get("id", ""))
            if not note_id:
                continue

            seen_ids.add(note_id)
            mtime = path.stat().st_mtime
            existing = get_note_row(db, note_id)
            if not force and existing and existing["mtime"] == mtime:
                result.skipped += 1
                continue

            note_type = str(nf.metadata.get("type", ""))
            tags: list[str] = list(nf.metadata.get("tags") or [])
            title = str(nf.metadata.get("title", ""))
            scope = str(nf.metadata.get("project", "shared"))
            status = str(nf.metadata.get("status", "draft"))

            if len(nf.body) > _MAX_BODY_CHARS:
                print(
                    f"WARNING: truncated {note_id} ({len(nf.body)} chars → {_MAX_BODY_CHARS})",
                    file=sys.stderr,
                )

            embedding: list[float] = model.encode(
                _embed_text(note_type, tags, title, nf.body)
            ).tolist()
            indexed_at = datetime.now(UTC).isoformat()
            upsert_note(
                db, note_id, str(path), note_type, scope, status, indexed_at, mtime, embedding
            )
            result.indexed += 1

    result.removed = _remove_stale_notes(db, seen_ids)

    return result
