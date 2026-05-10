import json as _json
import os
from datetime import date
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from vault.application.approver import ApprovalError
from vault.application.approver import approve as _approve
from vault.application.approver import deprecate as _deprecate
from vault.application.approver import propose as _propose
from vault.application.approver import reject as _reject
from vault.application.creator import CreateError, create_note
from vault.application.editor import EditError, open_in_editor, resolve_note_path
from vault.application.initializer import InitError, init_project_vault, init_shared_vault
from vault.application.linker import LinkError
from vault.application.linker import link as _link
from vault.application.linker import unlink as _unlink
from vault.application.lister import ShowError, list_notes, show_note
from vault.application.promoter import PromoteError
from vault.application.promoter import promote as _promote
from vault.application.resolver import ResolutionError, resolve
from vault.application.reviewer import review as _review
from vault.application.validator import validate_path, validate_vault
from vault.domain.note_type import NoteType
from vault.infrastructure.config import ConfigError, load_global_config

app = typer.Typer(help="Atomic note vault for codified engineering knowledge")

_console = Console()


def _to_jsonable(obj: object) -> object:
    if isinstance(obj, dict):
        return {k: _to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_jsonable(x) for x in obj]
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    return obj

_init_app = typer.Typer()
app.add_typer(_init_app, name="init", invoke_without_command=True)


def _global_config_path() -> Path:
    override = os.environ.get("VAULT_CONFIG_PATH")
    if override:
        return Path(override)
    return Path("~/.config/vault/config.toml").expanduser()


@_init_app.callback(invoke_without_command=True)
def init(
    shared: bool = typer.Option(False, "--shared", help="Initialize the central shared vault"),
    project: bool = typer.Option(False, "--project", help="Initialize a project-local .vault/"),
    path: Path | None = typer.Option(None, "--path", help="Shared vault path (with --shared)"),
    name: str | None = typer.Option(None, "--name", help="Project name (with --project)"),
) -> None:
    """Initialize a shared or project vault."""
    if not (shared ^ project):
        typer.echo("Error: must specify exactly one of --shared or --project", err=True)
        raise typer.Exit(code=2)
    try:
        if shared:
            target = path or Path("~/vault").expanduser()
            init_shared_vault(shared_path=target, config_path=_global_config_path())
            typer.echo(f"Initialized shared vault at {target}")
        else:
            init_project_vault(repo_root=Path.cwd(), project_name=name)
            typer.echo(f"Initialized project vault at {Path.cwd() / '.vault'}")
    except InitError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e


def _load_resolved(scope_override: str | None):  # noqa: ANN202
    if scope_override is not None and scope_override not in ("shared", "project"):
        raise typer.BadParameter(
            f"scope must be 'shared' or 'project', got {scope_override!r}",
            param_hint="'--scope'",
        )
    try:
        cfg = load_global_config(_global_config_path())
    except ConfigError as e:
        typer.echo(f"Error: config error: {e}", err=True)
        raise typer.Exit(code=1) from e
    return resolve(
        cwd=Path.cwd(),
        shared_path=cfg.shared_path,
        scope_override=scope_override,
        default_scope=cfg.default_scope,
    )


@app.command()
def new(
    type_: Annotated[str, typer.Argument(metavar="TYPE", help="One of the 6 note types")],
    title: Annotated[str, typer.Argument(help="Note title")],
    scope: Annotated[str | None, typer.Option("--scope", help="shared | project")] = None,
    tags: Annotated[list[str] | None, typer.Option("--tag", help="Tag (repeatable)")] = None,
    no_editor: Annotated[bool, typer.Option("--no-editor", help="Skip opening $EDITOR")] = False,
) -> None:
    """Create a new note in the active staging area."""
    try:
        note_type = NoteType(type_)
    except ValueError as e:
        typer.echo(f"Error: invalid type {type_!r}", err=True)
        raise typer.Exit(code=2) from e
    try:
        resolved = _load_resolved(scope)
        nid = create_note(
            resolved=resolved,
            note_type=note_type,
            title=title,
            tags=tags or [],
            today=date.today(),
        )
    except (CreateError, ResolutionError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(nid)
    if not no_editor:
        cfg = load_global_config(_global_config_path())
        try:
            resolved2 = _load_resolved(scope)
            path = resolve_note_path(resolved2, nid)
            open_in_editor(path, editor_setting=cfg.editor)
        except EditError as e:
            typer.echo(f"warning: editor not invoked: {e}", err=True)


@app.command(name="list")
def list_cmd(
    type_: Annotated[str | None, typer.Option("--type", help="Filter by note type")] = None,
    status: Annotated[str | None, typer.Option("--status", help="Filter by status")] = None,
    tag: Annotated[str | None, typer.Option("--tag", help="Filter by tag")] = None,
    scope: Annotated[str | None, typer.Option("--scope", help="shared | project")] = None,
    json_: Annotated[bool, typer.Option("--json", help="JSON output")] = False,
) -> None:
    """List notes in the active scope."""
    try:
        resolved = _load_resolved(scope)
    except ResolutionError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    try:
        note_type = NoteType(type_) if type_ else None
    except ValueError as e:
        typer.echo(f"Error: invalid type {type_!r}", err=True)
        raise typer.Exit(code=2) from e
    summaries = list_notes(resolved, note_type=note_type, tag=tag, status=status)
    if json_:
        payload = [
            {
                "id": s.id,
                "type": s.type,
                "status": s.status,
                "title": s.title,
                "tags": s.tags,
                "project": s.project,
                "path": str(s.path),
            }
            for s in summaries
        ]
        typer.echo(_json.dumps(payload))
        return
    table = Table(title="Notes")
    for col in ("id", "type", "status", "title", "tags"):
        table.add_column(col)
    for s in summaries:
        table.add_row(s.id, s.type, s.status, s.title, ",".join(s.tags))
    _console.print(table)


@app.command()
def show(
    note_id: Annotated[str, typer.Argument(help="Note ID")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
    json_: Annotated[bool, typer.Option("--json", help="JSON output")] = False,
) -> None:
    """Show a single note by ID."""
    try:
        resolved = _load_resolved(scope)
        nf = show_note(resolved, note_id)
    except (ResolutionError, ShowError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    if json_:
        typer.echo(_json.dumps({"metadata": _to_jsonable(nf.metadata), "body": nf.body}))
        return
    _console.print(nf.metadata)
    _console.print(nf.body, markup=False)


@app.command()
def validate(
    target: Annotated[Path | None, typer.Argument(help="Specific file to validate")] = None,
    all_: Annotated[bool, typer.Option("--all", help="Validate the entire active vault")] = False,
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Validate one note file or the entire active-scope vault."""
    if not (target or all_):
        typer.echo("Error: must pass a file path or --all", err=True)
        raise typer.Exit(code=2)
    if target and all_:
        typer.echo("Error: --all and a file path are mutually exclusive", err=True)
        raise typer.Exit(code=2)
    if target:
        report = validate_path(target)
    else:
        try:
            resolved = _load_resolved(scope)
        except ResolutionError as e:
            typer.echo(f"Error: {e}", err=True)
            raise typer.Exit(code=1) from e
        report = validate_vault(resolved)
    for path, msg in report.errors:
        typer.echo(f"ERROR {path}: {msg}")
    for sev, msg in report.warnings:
        typer.echo(f"{sev.value.upper()} {msg}")
    if report.errors:
        raise typer.Exit(code=1)


@app.command()
def link(
    a: Annotated[str, typer.Argument(help="First note ID")],
    b: Annotated[str, typer.Argument(help="Second note ID")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Add a bidirectional related link between two notes."""
    try:
        resolved = _load_resolved(scope)
        _link(resolved, a, b)
    except (ResolutionError, LinkError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e


@app.command()
def unlink(
    a: Annotated[str, typer.Argument(help="First note ID")],
    b: Annotated[str, typer.Argument(help="Second note ID")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Remove a bidirectional related link between two notes."""
    try:
        resolved = _load_resolved(scope)
        _unlink(resolved, a, b)
    except (ResolutionError, LinkError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e


@app.command()
def edit(
    note_id: Annotated[str, typer.Argument(help="Note ID to edit")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
    no_editor: Annotated[
        bool, typer.Option("--no-editor", help="Skip $EDITOR (for agents)")
    ] = False,
) -> None:
    """Open a note in $EDITOR (or skip with --no-editor)."""
    try:
        resolved = _load_resolved(scope)
        path = resolve_note_path(resolved, note_id)
    except (ResolutionError, EditError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    if no_editor:
        typer.echo(str(path))
        return
    cfg = load_global_config(_global_config_path())
    try:
        open_in_editor(path, editor_setting=cfg.editor)
    except EditError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e


@app.command()
def promote(
    note_id: Annotated[str, typer.Argument(help="Note ID to promote out of staging")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Move a staged note to its typed folder in the active vault."""
    try:
        resolved = _load_resolved(scope)
        new_path = _promote(resolved, note_id)
    except (ResolutionError, PromoteError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(f"Promoted to {new_path}")


@app.command()
def where(
    scope: Annotated[str | None, typer.Option("--scope")] = None,
    json_: Annotated[bool, typer.Option("--json", help="JSON output")] = False,
) -> None:
    """Print resolved shared and project vault paths."""
    try:
        resolved = _load_resolved(scope)
    except ResolutionError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    if json_:
        typer.echo(_json.dumps({
            "shared": str(resolved.shared_root),
            "project": str(resolved.project_root) if resolved.project_root else None,
            "project_name": resolved.project_name,
            "active_scope": resolved.active_scope,
        }))
        return
    typer.echo(f"shared: {resolved.shared_root}")
    typer.echo(f"project: {resolved.project_root if resolved.project_root else '<none>'}")
    typer.echo(f"project_name: {resolved.project_name or '<none>'}")
    typer.echo(f"active_scope: {resolved.active_scope}")


@app.command()
def propose(
    note_id: Annotated[str, typer.Argument(help="Note ID to submit for review")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Transition a draft note to proposed status."""
    try:
        resolved = _load_resolved(scope)
        _propose(resolved, note_id)
    except (ResolutionError, ApprovalError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(f"Proposed: {note_id}")


@app.command()
def review(
    note_id: Annotated[str, typer.Argument(help="Note ID to review interactively")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Interactively review a proposed note (accept / reject / skip)."""
    try:
        resolved = _load_resolved(scope)
        _review(resolved, note_id)
    except (ResolutionError, ApprovalError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e


@app.command()
def approve(
    note_id: Annotated[str, typer.Argument(help="Note ID to approve")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Approve a proposed note: validate and promote it out of staging."""
    try:
        resolved = _load_resolved(scope)
        _approve(resolved, note_id)
    except (ResolutionError, ApprovalError, PromoteError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(f"Approved: {note_id}")


@app.command()
def reject(
    note_id: Annotated[str, typer.Argument(help="Note ID to reject")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
    reason: Annotated[
        str | None, typer.Option("--reason", help="Reason for rejection")
    ] = None,
) -> None:
    """Reject a proposed note: return it to draft status."""
    try:
        resolved = _load_resolved(scope)
        _reject(resolved, note_id, reason=reason)
    except (ResolutionError, ApprovalError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(f"Rejected: {note_id}")


@app.command()
def deprecate(
    note_id: Annotated[str, typer.Argument(help="Note ID to deprecate")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
    reason: Annotated[
        str | None, typer.Option("--reason", help="Reason for deprecation")
    ] = None,
) -> None:
    """Mark a validated note as deprecated."""
    try:
        resolved = _load_resolved(scope)
        _deprecate(resolved, note_id, reason=reason)
    except (ResolutionError, ApprovalError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(f"Deprecated: {note_id}")
