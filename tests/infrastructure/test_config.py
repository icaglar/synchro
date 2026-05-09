from pathlib import Path

import pytest

from vault.infrastructure.config import (
    ConfigError,
    load_global_config,
    load_project_config,
)


def test_global_config_defaults_when_file_missing(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg = load_global_config(cfg_path)
    assert cfg.shared_path == Path("~/vault").expanduser()
    assert cfg.editor == "$EDITOR"
    assert cfg.default_scope == "project"


def test_global_config_reads_toml(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text('shared_path = "~/notes"\neditor = "vim"\ndefault_scope = "shared"\n')
    cfg = load_global_config(cfg_path)
    assert cfg.shared_path == Path("~/notes").expanduser()
    assert cfg.editor == "vim"
    assert cfg.default_scope == "shared"


def test_global_config_rejects_invalid_default_scope(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text('default_scope = "alien"\n')
    with pytest.raises(ConfigError, match="default_scope"):
        load_global_config(cfg_path)


def test_project_config_reads_name(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text('name = "synchro"\n')
    cfg = load_project_config(cfg_path)
    assert cfg.name == "synchro"


def test_project_config_missing_uses_dirname(tmp_path: Path):
    project_root = tmp_path / "my-repo"
    project_root.mkdir()
    cfg = load_project_config(project_root / ".vault" / "config.toml")
    assert cfg.name == "my-repo"


def test_project_config_rejects_empty_name(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text('name = ""\n')
    with pytest.raises(ConfigError, match="name"):
        load_project_config(cfg_path)


def test_global_config_raises_on_invalid_toml(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text("not = valid [ toml !!!\n")
    with pytest.raises(ConfigError, match="invalid TOML"):
        load_global_config(cfg_path)


def test_project_config_raises_on_invalid_toml(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text("not = valid [ toml !!!\n")
    with pytest.raises(ConfigError, match="invalid TOML"):
        load_project_config(cfg_path)
