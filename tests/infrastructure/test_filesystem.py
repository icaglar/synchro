from pathlib import Path

import pytest

from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import (
    NoteFile,
    VaultLayout,
    list_note_files,
    read_note_file,
    vault_root_marker,
    write_note_file,
)


@pytest.fixture
def tmp_vault(tmp_path: Path) -> Path:
    root = tmp_path / "vault"
    layout = VaultLayout(root)
    layout.scaffold()
    return root


def test_scaffold_creates_all_folders(tmp_vault: Path):
    for folder in (
        "concepts",
        "decisions",
        "edge-cases",
        "anti-patterns",
        "regulations",
        "patterns",
    ):
        assert (tmp_vault / folder).is_dir()
    assert (tmp_vault / "meta" / "staging").is_dir()
    assert (tmp_vault / vault_root_marker()).exists()


def test_write_and_read_note(tmp_vault: Path):
    body = "## Definition\nA token."
    metadata = {
        "id": "shared-concept-jwt",
        "type": "concept",
        "title": "JWT",
        "status": "validated",
        "tags": [],
        "created_at": "2026-05-09",
        "updated_at": "2026-05-09",
        "project": "shared",
        "source": {"type": "manual", "evidence": []},
        "schema_version": "1.0",
        "related": [],
    }
    target = tmp_vault / "concepts" / "jwt.md"
    write_note_file(target, metadata, body)
    nf = read_note_file(target)
    assert nf.metadata["id"] == "shared-concept-jwt"
    assert "## Definition" in nf.body


def test_list_note_files_finds_all_md(tmp_vault: Path):
    (tmp_vault / "concepts" / "a.md").write_text("---\nid: x\n---\nbody\n")
    (tmp_vault / "decisions" / "b.md").write_text("---\nid: y\n---\nbody\n")
    (tmp_vault / "decisions" / "ignore.txt").write_text("not a note")
    files = sorted(p.name for p in list_note_files(tmp_vault))
    assert files == ["a.md", "b.md"]


def test_list_note_files_filtered_by_type(tmp_vault: Path):
    (tmp_vault / "concepts" / "a.md").write_text("---\nid: x\n---\n\nbody\n")
    (tmp_vault / "decisions" / "b.md").write_text("---\nid: y\n---\n\nbody\n")
    files = list_note_files(tmp_vault, note_type=NoteType.CONCEPT)
    names = [p.name for p in files]
    assert names == ["a.md"]


def test_write_refuses_overwrite_without_flag(tmp_vault: Path):
    target = tmp_vault / "concepts" / "x.md"
    write_note_file(target, {"id": "x"}, "body")
    with pytest.raises(FileExistsError):
        write_note_file(target, {"id": "x"}, "body")


def test_note_file_dataclass(tmp_vault: Path):
    target = tmp_vault / "concepts" / "x.md"
    write_note_file(target, {"id": "x"}, "body")
    nf = read_note_file(target)
    assert isinstance(nf, NoteFile)
    assert nf.path == target
