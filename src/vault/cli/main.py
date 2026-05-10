import asyncio
import contextlib
import json as _json
import os
from datetime import date
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from vault.application.creator import CreateError, create_note
from vault.application.editor import EditError, open_in_editor, resolve_note_path
from vault.application.indexer import index_vault
from vault.application.initializer import InitError, init_project_vault, init_shared_vault
from vault.application.linker import LinkError
from vault.application.linker import link as _link
from vault.application.linker import unlink as _unlink
from vault.application.lister import ShowError, list_notes, show_note
from vault.application.promoter import PromoteError
from vault.application.promoter import promote as _promote
from vault.application.resolver import ResolutionError, find_project_vault, resolve
from vault.application.validator import validate_path, validate_vault
from vault.domain.note_type import NoteType
from vault.infrastructure.config import ConfigError, load_global_config
from vault.infrastructure.vector_store import open_db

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
    cfg = load_global_config(_global_config_path())
    scope = scope_override if scope_override in ("shared", "project") else None
    return resolve(
        cwd=Path.cwd(),
        shared_path=cfg.shared_path,
        scope_override=scope,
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
    note_type = NoteType(type_) if type_ else None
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
def index(
    scope: Annotated[str | None, typer.Option("--scope", help="shared | project")] = None,
    force: Annotated[
        bool, typer.Option("--force", help="Re-embed all notes even if unchanged")
    ] = False,
) -> None:
    """Build or update the semantic search index."""
    try:
        cfg = load_global_config(_global_config_path())
    except ConfigError as e:
        typer.echo(f"Error: config error: {e}", err=True)
        raise typer.Exit(code=1) from e

    if scope is not None and scope not in ("shared", "project"):
        typer.echo(f"Error: invalid scope {scope!r}; must be 'shared' or 'project'", err=True)
        raise typer.Exit(code=2)

    roots: list[Path] = []
    if scope in (None, "shared"):
        roots.append(cfg.shared_path)
    if scope in (None, "project"):
        found = find_project_vault(Path.cwd())
        if found:
            roots.append(found)
        elif scope == "project":
            typer.echo("Error: no project vault found in cwd ancestry", err=True)
            raise typer.Exit(code=1)

    with contextlib.closing(open_db(cfg.shared_path / "vault.db")) as db:
        result = index_vault(roots=roots, db=db, force=force)
    typer.echo(
        f"indexed {result.indexed} notes, "
        f"skipped {result.skipped} unchanged, "
        f"removed {result.removed} deleted"
    )


def _build_mcp_server(db):  # noqa: ANN001, ANN202
    import mcp.types as mcp_types
    from mcp.server import Server

    from vault.application.searcher import get_note as _get_note
    from vault.application.searcher import search_notes as _search_notes

    _valid_types = [t.value for t in NoteType]
    server = Server("vault")

    @server.list_tools()
    async def _list_tools() -> list[mcp_types.Tool]:
        return [
            mcp_types.Tool(
                name="search_notes",
                description=(
                    "Search vault engineering knowledge notes by natural language query."
                ),
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "n_results": {"type": "integer", "default": 5},
                        "note_type": {"type": "string"},
                        "scope": {"type": "string"},
                    },
                    "required": ["query"],
                },
            ),
            mcp_types.Tool(
                name="get_note",
                description="Get the full content of a vault note by its ID.",
                inputSchema={
                    "type": "object",
                    "properties": {"note_id": {"type": "string"}},
                    "required": ["note_id"],
                },
            ),
        ]

    @server.call_tool()
    async def _call_tool(name: str, arguments: dict) -> list[mcp_types.TextContent]:
        if name == "search_notes":
            query = arguments.get("query", "")
            n = min(int(arguments.get("n_results", 5)), 20)
            note_type = arguments.get("note_type") or None
            scope = arguments.get("scope") or None
            if note_type and note_type not in _valid_types:
                return [mcp_types.TextContent(
                    type="text",
                    text=_json.dumps({"error": "invalid_note_type", "valid": _valid_types}),
                )]
            results = _search_notes(
                db=db, query=query, n_results=n, note_type=note_type, scope=scope
            )
            payload = [
                {
                    "id": r.id,
                    "type": r.note_type,
                    "title": r.title,
                    "status": r.status,
                    "tags": r.tags,
                    "score": r.score,
                    "stale": r.stale,
                    "content": r.content,
                }
                for r in results
            ]
            return [mcp_types.TextContent(type="text", text=_json.dumps(payload))]

        if name == "get_note":
            note_id = arguments.get("note_id", "")
            result = _get_note(db=db, note_id=note_id)
            if result is None:
                return [mcp_types.TextContent(
                    type="text",
                    text=_json.dumps({"error": "not_found", "note_id": note_id}),
                )]
            return [mcp_types.TextContent(
                type="text",
                text=_json.dumps({"id": result.id, "path": result.path, "content": result.content}),
            )]

        return [mcp_types.TextContent(type="text", text=_json.dumps({"error": "unknown_tool"}))]

    return server


@app.command()
def mcp() -> None:
    """Start the MCP server for Claude Code integration."""
    try:
        cfg = load_global_config(_global_config_path())
    except ConfigError as e:
        typer.echo(f"Error: config error: {e}", err=True)
        raise typer.Exit(code=1) from e

    db_path = cfg.shared_path / "vault.db"
    if not db_path.exists():
        typer.echo("Error: index not found. Run 'vault index' first.", err=True)
        raise typer.Exit(code=1)

    db = open_db(db_path)
    server = _build_mcp_server(db)

    async def _run() -> None:
        from mcp.server.stdio import stdio_server

        async with stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream, write_stream, server.create_initialization_options()
            )

    asyncio.run(_run())
