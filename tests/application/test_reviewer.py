from datetime import date
from pathlib import Path

import pytest

from vault.application.approver import propose
from vault.application.creator import create_note
from vault.application.resolver import Resolved
from vault.application.reviewer import review
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout, read_note_file


@pytest.fixture
def proposed_note(tmp_path: Path) -> tuple[Resolved, str]:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    resolved = Resolved(
        shared_root=shared, project_root=None, project_name=None, active_scope="shared"
    )
    nid = create_note(resolved, NoteType.CONCEPT, "Test", [], date(2026, 5, 10))
    propose(resolved, nid)
    return resolved, nid


def test_review_accept_approves_and_promotes(proposed_note):
    resolved, nid = proposed_note
    review(resolved, nid, _prompt_fn=lambda _nf: ("a", None))
    concepts = resolved.shared_root / "concepts"
    promoted = next(concepts.glob("*.md"))
    nf = read_note_file(promoted)
    assert nf.metadata["status"] == "validated"
    assert nf.metadata["id"] == nid


def test_review_reject_with_reason(proposed_note):
    resolved, nid = proposed_note
    review(resolved, nid, _prompt_fn=lambda _nf: ("r", "Needs more detail"))
    staging = VaultLayout(resolved.shared_root).staging()
    nf = read_note_file(next(staging.glob("*.md")))
    assert nf.metadata["status"] == "draft"
    assert "Needs more detail" in nf.body


def test_review_skip_makes_no_changes(proposed_note):
    resolved, nid = proposed_note
    review(resolved, nid, _prompt_fn=lambda _nf: ("s", None))
    staging = VaultLayout(resolved.shared_root).staging()
    nf = read_note_file(next(staging.glob("*.md")))
    assert nf.metadata["status"] == "proposed"
