import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Scope = Literal["shared", "project"]


class ConfigError(Exception):
    pass


@dataclass
class GlobalConfig:
    shared_path: Path
    editor: str
    default_scope: Scope


@dataclass
class ProjectConfig:
    name: str


def load_global_config(path: Path) -> GlobalConfig:
    if not path.exists():
        return GlobalConfig(
            shared_path=Path("~/vault").expanduser(),
            editor="$EDITOR",
            default_scope="project",
        )
    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"invalid TOML in {path}: {e}") from e
    shared_raw = data.get("shared_path", "~/vault")
    editor = data.get("editor", "$EDITOR")
    scope = data.get("default_scope", "project")
    if scope not in ("shared", "project"):
        raise ConfigError(f"default_scope must be 'shared' or 'project', got {scope!r}")
    return GlobalConfig(
        shared_path=Path(shared_raw).expanduser(),
        editor=editor,
        default_scope=scope,
    )


def load_project_config(path: Path) -> ProjectConfig:
    if not path.exists():
        repo_dir = path.parent.parent if path.parent.name == ".vault" else path.parent
        return ProjectConfig(name=repo_dir.name)
    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"invalid TOML in {path}: {e}") from e
    name = data.get("name", "")
    if not isinstance(name, str) or not name.strip():
        raise ConfigError("project config field 'name' must be a non-empty string")
    return ProjectConfig(name=name.strip())
