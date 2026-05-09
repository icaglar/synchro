import os
from pathlib import Path

import typer

from vault.application.initializer import InitError, init_project_vault, init_shared_vault

app = typer.Typer(help="Atomic note vault for codified engineering knowledge")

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
