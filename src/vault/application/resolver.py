from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from vault.infrastructure.config import ConfigError, load_project_config
from vault.infrastructure.filesystem import vault_root_marker

Scope = Literal["shared", "project"]


class ResolutionError(Exception):
    pass


@dataclass
class Resolved:
    shared_root: Path
    project_root: Path | None
    project_name: str | None
    active_scope: Scope


def find_project_vault(start: Path) -> Path | None:
    marker = vault_root_marker()
    current = start.resolve()
    while True:
        candidate = current / ".vault"
        if (candidate / marker).exists():
            return candidate
        if current.parent == current:
            return None
        current = current.parent


def resolve(
    cwd: Path,
    shared_path: Path,
    scope_override: Scope | None,
    default_scope: Scope,
) -> Resolved:
    project_root = find_project_vault(cwd)
    project_name: str | None = None
    if project_root is not None:
        try:
            cfg = load_project_config(project_root / "config.toml")
        except ConfigError as e:
            raise ResolutionError(f"project config error: {e}") from e
        project_name = cfg.name

    active: Scope
    if scope_override is not None:
        active = scope_override
    elif project_root is not None and default_scope == "project":
        active = "project"
    else:
        active = "shared"

    if active == "project" and project_root is None:
        raise ResolutionError("no project vault found in cwd ancestry")
    if active == "shared" and not (shared_path / vault_root_marker()).exists():
        raise ResolutionError(f"shared vault not found at {shared_path}")

    return Resolved(
        shared_root=shared_path,
        project_root=project_root,
        project_name=project_name,
        active_scope=active,
    )
