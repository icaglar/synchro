from dataclasses import dataclass
from pathlib import Path

from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import NoteFile, list_note_files, read_note_file


class ShowError(Exception):
    pass


@dataclass
class NoteSummary:
    id: str
    type: str
    title: str
    status: str
    tags: list[str]
    project: str
    path: Path


def _scope_roots(resolved: Resolved) -> list[Path]:
    roots: list[Path] = []
    if resolved.active_scope == "shared":
        roots.append(resolved.shared_root)
    elif resolved.project_root is not None:
        roots.append(resolved.project_root)
    return roots


def list_notes(
    resolved: Resolved,
    note_type: NoteType | None = None,
    tag: str | None = None,
    status: str | None = None,
) -> list[NoteSummary]:
    out: list[NoteSummary] = []
    for root in _scope_roots(resolved):
        for path in list_note_files(root, note_type=None, include_staging=True):
            try:
                nf = read_note_file(path)
            except Exception:
                continue
            md = nf.metadata
            if note_type is not None and md.get("type") != note_type.value:
                continue
            tags = md.get("tags") or []
            if tag is not None and tag not in tags:
                continue
            if status is not None and md.get("status") != status:
                continue
            out.append(
                NoteSummary(
                    id=str(md.get("id", "")),
                    type=str(md.get("type", "")),
                    title=str(md.get("title", "")),
                    status=str(md.get("status", "")),
                    tags=list(tags),
                    project=str(md.get("project", "")),
                    path=path,
                )
            )
    out.sort(key=lambda s: s.id)
    return out


def show_note(resolved: Resolved, note_id: str) -> NoteFile:
    for root in _scope_roots(resolved):
        for path in list_note_files(root, include_staging=True):
            try:
                nf = read_note_file(path)
            except Exception:
                continue
            if nf.metadata.get("id") == note_id:
                return nf
    raise ShowError(f"note not found: {note_id}")
