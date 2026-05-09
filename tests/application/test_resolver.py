from pathlib import Path

import pytest

from vault.application.resolver import (
    ResolutionError,
    Resolved,
    find_project_vault,
    resolve,
)
from vault.infrastructure.filesystem import VaultLayout


@pytest.fixture
def shared_vault(tmp_path: Path) -> Path:
    root = tmp_path / "shared-vault"
    VaultLayout(root).scaffold()
    return root


@pytest.fixture
def project_vault(tmp_path: Path) -> Path:
    repo = tmp_path / "myrepo"
    (repo / "src").mkdir(parents=True)
    project_root = repo / ".vault"
    VaultLayout(project_root).scaffold()
    (project_root / "config.toml").write_text('name = "myrepo"\n')
    return repo


def test_find_project_vault_walks_up(project_vault: Path):
    deep = project_vault / "src"
    found = find_project_vault(deep)
    assert found == project_vault / ".vault"


def test_find_project_vault_returns_none_when_absent(tmp_path: Path):
    assert find_project_vault(tmp_path) is None


def test_resolve_with_project_and_shared(shared_vault: Path, project_vault: Path):
    res = resolve(
        cwd=project_vault / "src",
        shared_path=shared_vault,
        scope_override=None,
        default_scope="project",
    )
    assert isinstance(res, Resolved)
    assert res.shared_root == shared_vault
    assert res.project_root == project_vault / ".vault"
    assert res.project_name == "myrepo"
    assert res.active_scope == "project"


def test_resolve_falls_back_to_shared_when_no_project(shared_vault: Path, tmp_path: Path):
    res = resolve(
        cwd=tmp_path,
        shared_path=shared_vault,
        scope_override=None,
        default_scope="project",
    )
    assert res.project_root is None
    assert res.active_scope == "shared"


def test_resolve_scope_override_to_shared(shared_vault: Path, project_vault: Path):
    res = resolve(
        cwd=project_vault / "src",
        shared_path=shared_vault,
        scope_override="shared",
        default_scope="project",
    )
    assert res.active_scope == "shared"


def test_resolve_explicit_project_scope_without_project_fails(shared_vault: Path, tmp_path: Path):
    with pytest.raises(ResolutionError, match="no project vault"):
        resolve(
            cwd=tmp_path,
            shared_path=shared_vault,
            scope_override="project",
            default_scope="project",
        )


def test_resolve_missing_shared_raises(tmp_path: Path):
    nonexistent = tmp_path / "missing"
    with pytest.raises(ResolutionError, match="shared vault not found"):
        resolve(
            cwd=tmp_path,
            shared_path=nonexistent,
            scope_override="shared",
            default_scope="shared",
        )


def test_resolve_raises_when_project_config_is_corrupt(shared_vault: Path, tmp_path: Path):
    # Chaos: project .vault exists but config.toml is invalid TOML.
    repo = tmp_path / "badrepo"
    (repo / "src").mkdir(parents=True)
    project_root = repo / ".vault"
    VaultLayout(project_root).scaffold()
    (project_root / "config.toml").write_text("not = valid [ toml !!!\n")
    with pytest.raises(ResolutionError, match="config error"):
        resolve(
            cwd=repo / "src",
            shared_path=shared_vault,
            scope_override=None,
            default_scope="project",
        )


def test_resolve_default_scope_shared_with_project_present(shared_vault: Path, project_vault: Path):
    """Cover branch: project_root is not None but default_scope != 'project' → active = 'shared'."""
    res = resolve(
        cwd=project_vault / "src",
        shared_path=shared_vault,
        scope_override=None,
        default_scope="shared",
    )
    assert res.active_scope == "shared"
    assert res.project_root == project_vault / ".vault"
