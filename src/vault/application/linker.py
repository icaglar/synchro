from vault.application.lister import ShowError, show_note
from vault.application.resolver import Resolved
from vault.infrastructure.filesystem import NoteFile
from vault.infrastructure.frontmatter import dump_note


class LinkError(Exception):
    pass


def _write_back(nf: NoteFile) -> None:
    nf.path.write_text(dump_note(nf.metadata, nf.body), encoding="utf-8")


def _mutate_related(nf: NoteFile, peer: str, *, add: bool) -> None:
    related = list(nf.metadata.get("related") or [])
    if add:
        if peer not in related:
            related.append(peer)
    else:
        related = [r for r in related if r != peer]
    nf.metadata["related"] = related
    _write_back(nf)


def _find(resolved: Resolved, note_id: str) -> NoteFile:
    try:
        return show_note(resolved, note_id)
    except ShowError as e:
        raise LinkError(f"note not found: {note_id}") from e


def link(resolved: Resolved, a: str, b: str) -> None:
    if a == b:
        raise LinkError("cannot link a note to itself")
    note_a = _find(resolved, a)
    note_b = _find(resolved, b)
    _mutate_related(note_a, b, add=True)
    _mutate_related(note_b, a, add=True)


def unlink(resolved: Resolved, a: str, b: str) -> None:
    if a == b:
        raise LinkError("cannot unlink a note from itself")
    note_a = _find(resolved, a)
    note_b = _find(resolved, b)
    _mutate_related(note_a, b, add=False)
    _mutate_related(note_b, a, add=False)
