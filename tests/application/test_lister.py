from datetime import date
from pathlib import Path

import pytest

from vault.application.creator import create_note
from vault.application.lister import (
    NoteSummary,
    ShowError,
    list_notes,
    show_note,
)
from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout


@pytest.fixture
def populated(tmp_path: Path) -> Resolved:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    res = Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")
    create_note(res, NoteType.CONCEPT, "JWT", ["auth"], date(2026, 5, 9))
    create_note(res, NoteType.DECISION, "Use JWT", [], date(2026, 5, 9))
    return res


def test_list_returns_summaries(populated: Resolved):
    summaries = list_notes(populated)
    assert len(summaries) == 2
    ids = sorted(s.id for s in summaries)
    assert ids == ["shared-adr-0001", "shared-concept-jwt"]
    for s in summaries:
        assert isinstance(s, NoteSummary)
        assert s.status == "draft"


def test_list_filter_by_type(populated: Resolved):
    summaries = list_notes(populated, note_type=NoteType.CONCEPT)
    assert [s.id for s in summaries] == ["shared-concept-jwt"]


def test_list_filter_by_tag(populated: Resolved):
    summaries = list_notes(populated, tag="auth")
    assert [s.id for s in summaries] == ["shared-concept-jwt"]


def test_list_filter_by_status(populated: Resolved):
    summaries = list_notes(populated, status="validated")
    assert summaries == []


def test_show_returns_full_note(populated: Resolved):
    note = show_note(populated, "shared-concept-jwt")
    assert note.metadata["id"] == "shared-concept-jwt"
    assert "TODO" in note.body


def test_show_unknown_id_raises(populated: Resolved):
    with pytest.raises(ShowError, match="not found"):
        show_note(populated, "shared-concept-missing")
