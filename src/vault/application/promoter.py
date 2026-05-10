from pathlib import Path

from vault.application.resolver import Resolved
from vault.domain.note_type import FOLDER, NoteType
from vault.infrastructure.filesystem import VaultLayout, list_note_files, read_note_file
from vault.infrastructure.frontmatter import FrontmatterParseError


class PromoteError(Exception):
    pass


def _scope_root(resolved: Resolved) -> Path:
    if resolved.active_scope == "shared":
        return resolved.shared_root
    if resolved.project_root is not None:
        return resolved.project_root
    raise PromoteError("no vault root found for active scope")


def promote(resolved: Resolved, note_id: str) -> Path:
    root = _scope_root(resolved)
    staging = VaultLayout(root).staging()
    for path in staging.glob("*.md"):
        try:
            nf = read_note_file(path)
        except (OSError, FrontmatterParseError):
            continue
        if nf.metadata.get("id") == note_id:
            note_type = NoteType(nf.metadata["type"])
            target_dir = root / FOLDER[note_type]
            target_dir.mkdir(exist_ok=True)
            target = target_dir / path.name
            if target.exists():
                raise PromoteError(f"target already exists: {target}")
            path.rename(target)
            return target
    # Not in staging — check if already promoted
    for path in list_note_files(root):
        try:
            nf = read_note_file(path)
        except (OSError, FrontmatterParseError):
            continue
        if nf.metadata.get("id") == note_id:
            raise PromoteError(f"note {note_id} not in staging (already promoted)")
    raise PromoteError(f"note not found: {note_id}")


def check_promote_preconditions(resolved: Resolved, note_id: str) -> None:
    """Raises PromoteError if the note cannot be promoted to its typed folder."""
    root = _scope_root(resolved)
    staging = VaultLayout(root).staging()
    for path in staging.glob("*.md"):
        try:
            nf = read_note_file(path)
        except (OSError, FrontmatterParseError):
            continue
        if nf.metadata.get("id") == note_id:
            note_type = NoteType(nf.metadata["type"])
            target_dir = root / FOLDER[note_type]
            target = target_dir / path.name
            if target.exists():
                raise PromoteError(f"target already exists: {target}")
            return
    raise PromoteError(f"note not found in staging: {note_id}")
