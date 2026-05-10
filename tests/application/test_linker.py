from datetime import date
from pathlib import Path

import pytest

from vault.application.creator import create_note
from vault.application.linker import LinkError, link, unlink
from vault.application.lister import show_note
from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout


@pytest.fixture
def two_notes(tmp_path: Path) -> tuple[Resolved, str, str]:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    res = Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")
    a = create_note(res, NoteType.CONCEPT, "JWT", [], date(2026, 5, 9))
    b = create_note(res, NoteType.PATTERN, "Token Rotation", [], date(2026, 5, 9))
    return res, a, b


def test_link_adds_bidirectional(two_notes):
    res, a, b = two_notes
    link(res, a, b)
    na = show_note(res, a)
    nb = show_note(res, b)
    assert b in na.metadata["related"]
    assert a in nb.metadata["related"]


def test_link_idempotent(two_notes):
    res, a, b = two_notes
    link(res, a, b)
    link(res, a, b)
    na = show_note(res, a)
    assert na.metadata["related"].count(b) == 1


def test_unlink_removes_bidirectional(two_notes):
    res, a, b = two_notes
    link(res, a, b)
    unlink(res, a, b)
    na = show_note(res, a)
    nb = show_note(res, b)
    assert b not in na.metadata["related"]
    assert a not in nb.metadata["related"]


def test_link_self_rejected(two_notes):
    res, a, _ = two_notes
    with pytest.raises(LinkError, match="self"):
        link(res, a, a)


def test_link_unknown_id(two_notes):
    res, a, _ = two_notes
    with pytest.raises(LinkError, match="not found"):
        link(res, a, "shared-concept-missing")
