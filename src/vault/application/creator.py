from dataclasses import dataclass
from datetime import date
from pathlib import Path

from vault.application.resolver import Resolved
from vault.domain.note_id import NoteId, next_decision_number, slugify
from vault.domain.note_type import ID_PREFIX, NoteType
from vault.domain.source import Source, SourceType
from vault.domain.status import Status
from vault.infrastructure.filesystem import (
    VaultLayout,
    list_note_files,
    read_note_file,
    write_note_file,
)
from vault.infrastructure.frontmatter import FrontmatterParseError


class CreateError(Exception):
    pass


@dataclass
class _ScopeContext:
    root: Path
    scope_name: str


def _scope_context(resolved: Resolved) -> _ScopeContext:
    if resolved.active_scope == "shared":
        return _ScopeContext(root=resolved.shared_root, scope_name="shared")
    if resolved.project_root is None or resolved.project_name is None:
        raise CreateError("project scope active but project vault not resolved")
    return _ScopeContext(root=resolved.project_root, scope_name=resolved.project_name)


def _existing_ids(root: Path) -> list[str]:
    ids: list[str] = []
    for path in list_note_files(root, include_staging=True):
        try:
            nf = read_note_file(path)
        except (OSError, FrontmatterParseError):
            continue
        raw = nf.metadata.get("id")
        if isinstance(raw, str):
            ids.append(raw)
    return ids


def create_note(
    resolved: Resolved,
    note_type: NoteType,
    title: str,
    tags: list[str],
    today: date,
) -> str:
    ctx = _scope_context(resolved)
    existing = _existing_ids(ctx.root)

    if note_type is NoteType.DECISION:
        suffix = next_decision_number(existing)
    else:
        suffix = slugify(title)
        if not suffix:
            raise CreateError(f"title {title!r} produces empty slug")

    nid = NoteId(scope=ctx.scope_name, type=note_type, suffix=suffix)
    nid_str = str(nid)

    if nid_str in existing:
        raise CreateError(f"id collision: {nid_str} already exists in scope {ctx.scope_name!r}")

    metadata = {
        "id": nid_str,
        "type": note_type.value,
        "title": title,
        "status": Status.DRAFT.value,
        "tags": tags,
        "created_at": today.isoformat(),
        "updated_at": today.isoformat(),
        "project": ctx.scope_name,
        "source": Source(type=SourceType.MANUAL).model_dump(mode="json"),
        "schema_version": "1.0",
        "related": [],
    }
    body = "## TODO\nFill in the body.\n"
    target = VaultLayout(ctx.root).staging() / f"{ID_PREFIX[note_type]}-{suffix}.md"
    write_note_file(target, metadata, body)
    return nid_str
