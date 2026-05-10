from datetime import date
from pathlib import Path

import pytest

from vault.application.approver import ApprovalError, approve, deprecate, propose, reject
from vault.application.creator import create_note
from vault.application.promoter import PromoteError
from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout, read_note_file
from vault.infrastructure.frontmatter import dump_note


@pytest.fixture
def resolved_shared(tmp_path: Path) -> Resolved:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    return Resolved(
        shared_root=shared, project_root=None, project_name=None, active_scope="shared"
    )


@pytest.fixture
def draft_note(resolved_shared: Resolved) -> tuple[Resolved, str]:
    nid = create_note(resolved_shared, NoteType.CONCEPT, "Test", [], date(2026, 5, 10))
    return resolved_shared, nid


@pytest.fixture
def proposed_note(draft_note: tuple[Resolved, str]) -> tuple[Resolved, str]:
    resolved, nid = draft_note
    propose(resolved, nid)
    return resolved, nid


@pytest.fixture
def validated_note(proposed_note: tuple[Resolved, str]) -> tuple[Resolved, str]:
    resolved, nid = proposed_note
    approve(resolved, nid)
    return resolved, nid


# ── propose ───────────────────────────────────────────────────────────────────

def test_propose_draft_to_proposed(draft_note):
    resolved, nid = draft_note
    path = propose(resolved, nid)
    nf = read_note_file(path)
    assert nf.metadata["status"] == "proposed"
    assert nf.metadata["updated_at"] == date.today()


def test_propose_non_draft_raises(proposed_note):
    resolved, nid = proposed_note
    with pytest.raises(ApprovalError, match="cannot propose"):
        propose(resolved, nid)


# ── approve ───────────────────────────────────────────────────────────────────

def test_approve_proposed_to_validated_and_promoted(proposed_note):
    resolved, nid = proposed_note
    path = approve(resolved, nid)
    nf = read_note_file(path)
    assert nf.metadata["status"] == "validated"
    assert path.parent.name == "concepts"


def test_approve_non_proposed_raises(draft_note):
    resolved, nid = draft_note
    with pytest.raises(ApprovalError, match="cannot approve"):
        approve(resolved, nid)


def test_approve_raises_promote_error_before_frontmatter_write_when_target_exists(proposed_note):
    resolved, nid = proposed_note
    staging_files = list(VaultLayout(resolved.shared_root).staging().glob("*.md"))
    target = resolved.shared_root / "concepts" / staging_files[0].name
    target.parent.mkdir(exist_ok=True)
    target.touch()
    with pytest.raises(PromoteError):
        approve(resolved, nid)
    # frontmatter must NOT have been mutated — status still "proposed"
    nf = read_note_file(staging_files[0])
    assert nf.metadata["status"] == "proposed"


# ── reject ────────────────────────────────────────────────────────────────────

def test_reject_proposed_to_draft(proposed_note):
    resolved, nid = proposed_note
    path = reject(resolved, nid)
    nf = read_note_file(path)
    assert nf.metadata["status"] == "draft"
    assert path.parent.name == "staging"


def test_reject_with_reason_adds_review_notes(proposed_note):
    resolved, nid = proposed_note
    path = reject(resolved, nid, reason="Definition section eksik")
    nf = read_note_file(path)
    assert "## Review Notes" in nf.body
    assert "Definition section eksik" in nf.body


def test_reject_replaces_existing_review_notes_and_preserves_trailing_section(proposed_note):
    resolved, nid = proposed_note
    staging = VaultLayout(resolved.shared_root).staging()
    path = next(staging.glob("*.md"))
    nf = read_note_file(path)
    # Inject an existing Review Notes section with content after it
    body = nf.body.rstrip("\n") + "\n\n## Review Notes\n\nOld reason\n\n## References\n\nSome refs\n"
    path.write_text(dump_note(nf.metadata, body), encoding="utf-8")
    reject(resolved, nid, reason="New reason")
    nf2 = read_note_file(path)
    assert "New reason" in nf2.body
    assert "Old reason" not in nf2.body
    assert "## References" in nf2.body


def test_reject_non_proposed_raises(draft_note):
    resolved, nid = draft_note
    with pytest.raises(ApprovalError, match="cannot reject"):
        reject(resolved, nid)


# ── deprecate ─────────────────────────────────────────────────────────────────

def test_deprecate_validated_to_deprecated(validated_note):
    resolved, nid = validated_note
    path = deprecate(resolved, nid)
    nf = read_note_file(path)
    assert nf.metadata["status"] == "deprecated"


def test_deprecate_with_reason_adds_review_notes(validated_note):
    resolved, nid = validated_note
    path = deprecate(resolved, nid, reason="No longer used")
    nf = read_note_file(path)
    assert "## Review Notes" in nf.body
    assert "No longer used" in nf.body


def test_deprecate_non_validated_raises(draft_note):
    resolved, nid = draft_note
    with pytest.raises(ApprovalError, match="cannot deprecate"):
        deprecate(resolved, nid)
