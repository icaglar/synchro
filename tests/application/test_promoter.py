from datetime import date
from pathlib import Path

import pytest

from vault.application.creator import create_note
from vault.application.promoter import PromoteError, promote
from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout


@pytest.fixture
def staged(tmp_path: Path) -> tuple[Resolved, str]:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    res = Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")
    nid = create_note(res, NoteType.CONCEPT, "JWT", [], date(2026, 5, 9))
    return res, nid


def test_promote_moves_to_typed_folder(staged):
    res, nid = staged
    new_path = promote(res, nid)
    assert new_path.parent.name == "concepts"
    assert new_path.exists()
    # staging should no longer have it
    staging = res.shared_root / "meta" / "staging"
    assert not list(staging.glob("*.md"))


def test_promote_unknown_id_raises(staged):
    res, _ = staged
    with pytest.raises(PromoteError, match="not found"):
        promote(res, "shared-concept-missing")


def test_promote_already_promoted_idempotent(staged):
    res, nid = staged
    promote(res, nid)
    # promoting again should fail because the file is no longer in staging
    with pytest.raises(PromoteError, match="not in staging"):
        promote(res, nid)
