from datetime import date
from pathlib import Path

import pytest

from vault.application.creator import create_note
from vault.application.editor import EditError, open_in_editor, resolve_note_path
from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout


@pytest.fixture
def populated(tmp_path: Path) -> Resolved:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    res = Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")
    create_note(res, NoteType.CONCEPT, "JWT", [], date(2026, 5, 9))
    return res


def test_resolve_note_path_finds_file(populated: Resolved):
    p = resolve_note_path(populated, "shared-concept-jwt")
    assert p.exists()


def test_resolve_note_path_unknown_raises(populated: Resolved):
    with pytest.raises(EditError, match="not found"):
        resolve_note_path(populated, "shared-concept-missing")


def test_open_in_editor_invokes_subprocess(populated: Resolved, monkeypatch):
    calls: list[list[str]] = []

    def fake_run(cmd, check):
        calls.append(cmd)

        class _R:
            returncode = 0

        return _R()

    monkeypatch.setattr("subprocess.run", fake_run)
    monkeypatch.setenv("EDITOR", "myedit")
    p = resolve_note_path(populated, "shared-concept-jwt")
    open_in_editor(p, editor_setting="$EDITOR")
    assert calls and calls[0][0] == "myedit"
    assert str(p) in calls[0]


def test_open_in_editor_explicit_setting(populated: Resolved, monkeypatch):
    seen: list[list[str]] = []
    def fake_run2(cmd, check):
        seen.append(cmd)
        return type("R", (), {"returncode": 0})()

    monkeypatch.setattr("subprocess.run", fake_run2)
    p = resolve_note_path(populated, "shared-concept-jwt")
    open_in_editor(p, editor_setting="vim")
    assert seen[0][0] == "vim"


def test_open_in_editor_unset_raises(populated: Resolved, monkeypatch):
    monkeypatch.delenv("EDITOR", raising=False)
    p = resolve_note_path(populated, "shared-concept-jwt")
    with pytest.raises(EditError, match="EDITOR"):
        open_in_editor(p, editor_setting="$EDITOR")
