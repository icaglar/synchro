from pathlib import Path

from vault.infrastructure.filesystem import VaultLayout


class InitError(Exception):
    pass


def init_shared_vault(shared_path: Path, config_path: Path) -> None:
    if shared_path.exists() and any(shared_path.iterdir()):
        raise InitError(f"shared vault path already exists and is not empty: {shared_path}")
    VaultLayout(shared_path).scaffold()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        f'shared_path = "{shared_path}"\neditor = "$EDITOR"\ndefault_scope = "project"\n'
    )


def init_project_vault(repo_root: Path, project_name: str | None) -> None:
    project_root = repo_root / ".vault"
    if project_root.exists() and any(project_root.iterdir()):
        raise InitError(f"project vault already exists at: {project_root}")
    VaultLayout(project_root).scaffold()
    name = project_name or repo_root.resolve().name
    (project_root / "config.toml").write_text(f'name = "{name}"\n')
