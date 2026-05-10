from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from sentence_transformers import SentenceTransformer

from vault.infrastructure.vector_store import get_note_row, search_vectors

_MODEL_NAME = "all-MiniLM-L6-v2"
_cached_model: SentenceTransformer | None = None
_MAX_COSINE_DISTANCE = 2.0


def _get_model() -> SentenceTransformer:
    global _cached_model
    if _cached_model is None:
        _cached_model = SentenceTransformer(_MODEL_NAME)
    return _cached_model


@dataclass
class SearchResult:
    id: str
    note_type: str
    title: str
    status: str
    tags: list[str]
    score: float
    stale: bool
    content: str


@dataclass
class NoteResult:
    id: str
    path: str
    content: str


def _score(distance: float) -> float:
    return round(max(0.0, 1.0 - distance / _MAX_COSINE_DISTANCE), 4)


def _is_stale(row: dict) -> bool:
    try:
        return Path(row["path"]).stat().st_mtime != row["mtime"]
    except FileNotFoundError:
        return True


def _read(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def _frontmatter_lines(content: str) -> list[str]:
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return []
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i]
    return []


def _extract_title(content: str) -> str:
    for line in _frontmatter_lines(content):
        if line.startswith("title:"):
            return line.split(":", 1)[1].strip().strip("\"'")
    return ""


def _extract_tags(content: str) -> list[str]:
    lines = _frontmatter_lines(content)
    tags: list[str] = []
    in_tags = False
    for line in lines:
        if line.startswith("tags:"):
            rest = line.split(":", 1)[1].strip()
            if rest.startswith("["):
                return [t.strip().strip("'\"") for t in rest.strip("[]").split(",") if t.strip()]
            in_tags = True
            continue
        if in_tags:
            stripped = line.lstrip()
            if stripped.startswith("- "):
                tags.append(stripped[2:].strip())
            elif stripped == "":
                continue  # skip blank lines within block sequence
            else:
                break
    return tags


def search_notes(
    db: sqlite3.Connection,
    query: str,
    n_results: int,
    note_type: str | None,
    scope: str | None,
) -> list[SearchResult]:
    model = _get_model()
    query_vec: list[float] = model.encode(query).tolist()
    rows = search_vectors(db, query_vec, n=n_results, note_type=note_type, scope=scope)
    results: list[SearchResult] = []
    for row in rows:
        content = _read(row["path"])
        results.append(SearchResult(
            id=row["id"],
            note_type=row["note_type"],
            title=_extract_title(content),
            status=row["status"],
            tags=_extract_tags(content),
            score=_score(row["distance"]),
            stale=_is_stale(row),
            content=content,
        ))
    return results


def get_note(db: sqlite3.Connection, note_id: str) -> NoteResult | None:
    row = get_note_row(db, note_id)
    if row is None:
        return None
    return NoteResult(id=row["id"], path=row["path"], content=_read(row["path"]))
