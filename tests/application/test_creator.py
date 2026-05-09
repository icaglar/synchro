from datetime import date
from pathlib import Path

import pytest

from vault.application.creator import CreateError, create_note
from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout, list_note_files, read_note_file


@pytest.fixture
def resolved(tmp_path: Path) -> Resolved:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    return Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")


def test_create_concept_writes_to_staging(resolved: Resolved):
    note_id = create_note(
        resolved=resolved,
        note_type=NoteType.CONCEPT,
        title="JWT",
        tags=["auth"],
        today=date(2026, 5, 9),
    )
    assert note_id == "shared-concept-jwt"
    files = list_note_files(resolved.shared_root, include_staging=True)
    staging_files = [f for f in files if "staging" in f.parts]
    assert len(staging_files) == 1
    nf = read_note_file(staging_files[0])
    assert nf.metadata["id"] == "shared-concept-jwt"
    assert nf.metadata["status"] == "draft"


def test_create_decision_auto_increments(resolved: Resolved):
    create_note(resolved, NoteType.DECISION, "First", [], date(2026, 5, 9))
    second = create_note(resolved, NoteType.DECISION, "Second", [], date(2026, 5, 9))
    assert second.endswith("-adr-0002")


def test_create_collision_aborts(resolved: Resolved):
    create_note(resolved, NoteType.CONCEPT, "JWT", [], date(2026, 5, 9))
    with pytest.raises(CreateError, match="collision"):
        create_note(resolved, NoteType.CONCEPT, "JWT", [], date(2026, 5, 9))


def test_create_decision_skips_collision_naturally(resolved: Resolved):
    # decisions auto-increment, so back-to-back creates never collide
    a = create_note(resolved, NoteType.DECISION, "A", [], date(2026, 5, 9))
    b = create_note(resolved, NoteType.DECISION, "B", [], date(2026, 5, 9))
    assert a != b


def test_create_empty_slug_raises(resolved: Resolved):
    # A title that produces an empty slug (only special chars) must raise CreateError.
    with pytest.raises(CreateError, match="empty slug"):
        create_note(resolved, NoteType.CONCEPT, "---", [], date(2026, 5, 9))


def test_existing_ids_skips_unreadable_files(resolved: Resolved):
    # Write a file that is not valid YAML frontmatter; _existing_ids should skip it.
    staging = resolved.shared_root / "meta" / "staging"
    bad_file = staging / "concept-bad.md"
    bad_file.write_text("not frontmatter at all\n", encoding="utf-8")
    # Should still succeed without crashing; bad file is ignored.
    nid = create_note(resolved, NoteType.CONCEPT, "Good", [], date(2026, 5, 9))
    assert nid == "shared-concept-good"


def test_existing_ids_skips_file_without_string_id(resolved: Resolved):
    # A file with valid frontmatter but a non-string id should be skipped gracefully.
    staging = resolved.shared_root / "meta" / "staging"
    no_id_file = staging / "concept-noid.md"
    no_id_file.write_text("---\ntitle: no id here\n---\n\nBody.\n", encoding="utf-8")
    # Should not crash; non-string id field is ignored.
    nid = create_note(resolved, NoteType.CONCEPT, "Unique", [], date(2026, 5, 9))
    assert nid == "shared-concept-unique"


def test_create_project_scope_without_project_root_raises(tmp_path: Path):
    # Chaos: active_scope="project" but project_root/name are None — assert replaced by CreateError.
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    bad_resolved = Resolved(
        shared_root=shared, project_root=None, project_name=None, active_scope="project"
    )
    with pytest.raises(CreateError, match="project vault not resolved"):
        create_note(bad_resolved, NoteType.CONCEPT, "X", [], date(2026, 5, 9))


def test_create_uses_project_scope(tmp_path: Path):
    shared = tmp_path / "shared"
    project = tmp_path / "repo" / ".vault"
    VaultLayout(shared).scaffold()
    VaultLayout(project).scaffold()
    res = Resolved(
        shared_root=shared,
        project_root=project,
        project_name="repo",
        active_scope="project",
    )
    nid = create_note(res, NoteType.CONCEPT, "JWT", [], date(2026, 5, 9))
    assert nid == "repo-concept-jwt"
    files = list_note_files(project, include_staging=True)
    assert any("staging" in f.parts for f in files)
