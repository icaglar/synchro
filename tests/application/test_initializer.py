from pathlib import Path

import pytest

from vault.application.initializer import (
    InitError,
    init_project_vault,
    init_shared_vault,
)
from vault.infrastructure.filesystem import vault_root_marker


def test_init_shared_creates_layout_and_config(tmp_path: Path):
    shared = tmp_path / "vault"
    config_path = tmp_path / "config" / "config.toml"
    init_shared_vault(shared_path=shared, config_path=config_path)
    assert (shared / vault_root_marker()).exists()
    assert (shared / "concepts").is_dir()
    assert (shared / "meta" / "staging").is_dir()
    assert config_path.exists()
    assert "shared_path" in config_path.read_text()


def test_init_shared_refuses_overwrite(tmp_path: Path):
    shared = tmp_path / "vault"
    config_path = tmp_path / "config.toml"
    init_shared_vault(shared, config_path)
    with pytest.raises(InitError, match="already exists"):
        init_shared_vault(shared, config_path)


def test_init_project_creates_dot_vault(tmp_path: Path):
    repo = tmp_path / "myrepo"
    repo.mkdir()
    init_project_vault(repo, project_name="myrepo")
    assert (repo / ".vault" / vault_root_marker()).exists()
    assert (repo / ".vault" / "concepts").is_dir()
    cfg_text = (repo / ".vault" / "config.toml").read_text()
    assert 'name = "myrepo"' in cfg_text


def test_init_project_default_name_from_dirname(tmp_path: Path):
    repo = tmp_path / "auto-named"
    repo.mkdir()
    init_project_vault(repo, project_name=None)
    cfg_text = (repo / ".vault" / "config.toml").read_text()
    assert 'name = "auto-named"' in cfg_text
