import pytest

from vault.domain.status import Status


def test_status_values():
    assert Status.DRAFT.value == "draft"
    assert Status.PROPOSED.value == "proposed"
    assert Status.VALIDATED.value == "validated"
    assert Status.DEPRECATED.value == "deprecated"
    assert Status.SUPERSEDED.value == "superseded"


def test_status_from_string():
    assert Status("draft") is Status.DRAFT


def test_status_rejects_unknown():
    with pytest.raises(ValueError):
        Status("invalid")
