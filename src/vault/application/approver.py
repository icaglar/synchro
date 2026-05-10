import os
import re
from datetime import date
from pathlib import Path

from vault.application.lister import ShowError, show_note
from vault.application.promoter import check_promote_preconditions, promote
from vault.application.resolver import Resolved
from vault.infrastructure.filesystem import NoteFile
from vault.infrastructure.frontmatter import dump_note


class ApprovalError(Exception):
    pass


def _find_note(resolved: Resolved, note_id: str) -> NoteFile:
    try:
        return show_note(resolved, note_id)
    except ShowError as e:
        raise ApprovalError(f"note not found: {note_id}") from e


def _set_review_notes(body: str, reason: str) -> str:
    """Append or replace the ## Review Notes section in the note body."""
    new_section = f"## Review Notes\n\n{reason.strip()}\n"
    lines = body.split("\n")
    in_fence = False
    start_idx: int | None = None
    end_idx: int | None = None
    for i, line in enumerate(lines):
        if line.startswith("```") or line.startswith("~~~"):
            in_fence = not in_fence
        if not in_fence:
            if line == "## Review Notes":
                start_idx = i
            elif start_idx is not None and re.match(r"^#{1,6} ", line):
                end_idx = i
                break
    if start_idx is not None:
        tail = lines[end_idx:] if end_idx is not None else []
        return "\n".join(lines[:start_idx] + new_section.split("\n") + tail)
    return body.rstrip("\n") + "\n\n" + new_section


def _atomic_write(path: Path, content: str) -> None:
    tmp = path.parent / (path.name + ".tmp")
    try:
        tmp.write_text(content, encoding="utf-8")
        os.replace(str(tmp), str(path))
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def propose(resolved: Resolved, note_id: str) -> Path:
    nf = _find_note(resolved, note_id)
    current = str(nf.metadata.get("status", ""))
    if current != "draft":
        raise ApprovalError(f"cannot propose: status is {current!r}")
    nf.metadata["status"] = "proposed"
    nf.metadata["updated_at"] = date.today()
    _atomic_write(nf.path, dump_note(nf.metadata, nf.body))
    return nf.path


def approve(resolved: Resolved, note_id: str) -> Path:
    nf = _find_note(resolved, note_id)
    current = str(nf.metadata.get("status", ""))
    if current != "proposed":
        raise ApprovalError(f"cannot approve: status is {current!r}")
    check_promote_preconditions(resolved, note_id)
    nf.metadata["status"] = "validated"
    nf.metadata["updated_at"] = date.today()
    _atomic_write(nf.path, dump_note(nf.metadata, nf.body))
    return promote(resolved, note_id)


def reject(resolved: Resolved, note_id: str, reason: str | None = None) -> Path:
    nf = _find_note(resolved, note_id)
    current = str(nf.metadata.get("status", ""))
    if current != "proposed":
        raise ApprovalError(f"cannot reject: status is {current!r}")
    nf.metadata["status"] = "draft"
    nf.metadata["updated_at"] = date.today()
    body = _set_review_notes(nf.body, reason) if reason else nf.body
    _atomic_write(nf.path, dump_note(nf.metadata, body))
    return nf.path


def deprecate(resolved: Resolved, note_id: str, reason: str | None = None) -> Path:
    nf = _find_note(resolved, note_id)
    current = str(nf.metadata.get("status", ""))
    if current != "validated":
        raise ApprovalError(f"cannot deprecate: status is {current!r}")
    nf.metadata["status"] = "deprecated"
    nf.metadata["updated_at"] = date.today()
    body = _set_review_notes(nf.body, reason) if reason else nf.body
    _atomic_write(nf.path, dump_note(nf.metadata, body))
    return nf.path
