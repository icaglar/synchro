from datetime import date

import pytest
from pydantic import ValidationError

from vault.domain.note import (
    AntiPatternNote,
    ConceptNote,
    DecisionNote,
    EdgeCaseNote,
    PatternNote,
    RegulationNote,
    note_from_dict,
)
from vault.domain.note_type import NoteType
from vault.domain.source import Source, SourceType
from vault.domain.status import Status

VALID_BASE = {
    "id": "shared-concept-jwt",
    "type": "concept",
    "title": "JWT",
    "status": "validated",
    "tags": ["auth"],
    "created_at": date(2026, 5, 9),
    "updated_at": date(2026, 5, 9),
    "project": "shared",
    "source": {"type": "manual", "evidence": []},
    "schema_version": "1.0",
    "related": [],
}


def test_concept_note_minimal():
    n = ConceptNote.model_validate(VALID_BASE)
    assert n.id == "shared-concept-jwt"
    assert n.type is NoteType.CONCEPT
    assert n.status is Status.VALIDATED
    assert isinstance(n.source, Source)
    assert n.source.type is SourceType.MANUAL


def test_decision_note_extra_fields():
    data = {
        **VALID_BASE,
        "id": "synchro-adr-0007",
        "type": "decision",
        "project": "synchro",
        "supersedes": ["synchro-adr-0003"],
        "superseded_by": None,
    }
    n = DecisionNote.model_validate(data)
    assert n.supersedes == ["synchro-adr-0003"]
    assert n.superseded_by is None


def test_edge_case_note_triggers():
    data = {
        **VALID_BASE,
        "id": "synchro-edge-race",
        "type": "edge-case",
        "project": "synchro",
        "triggers": ["concurrent refresh"],
    }
    n = EdgeCaseNote.model_validate(data)
    assert n.triggers == ["concurrent refresh"]


def test_anti_pattern_alternative():
    data = {
        **VALID_BASE,
        "id": "shared-anti-long-jwt",
        "type": "anti-pattern",
        "alternative_id": "shared-pattern-token-rotation",
    }
    n = AntiPatternNote.model_validate(data)
    assert n.alternative_id == "shared-pattern-token-rotation"


def test_regulation_required_fields():
    data = {
        **VALID_BASE,
        "id": "shared-reg-gdpr-30",
        "type": "regulation",
        "jurisdiction": "EU",
        "effective_date": date(2018, 5, 25),
    }
    n = RegulationNote.model_validate(data)
    assert n.jurisdiction == "EU"


def test_regulation_missing_jurisdiction_fails():
    data = {
        **VALID_BASE,
        "id": "shared-reg-x",
        "type": "regulation",
        "effective_date": date(2026, 1, 1),
    }
    with pytest.raises(ValidationError, match="jurisdiction"):
        RegulationNote.model_validate(data)


def test_pattern_note_minimal():
    data = {**VALID_BASE, "id": "shared-pattern-x", "type": "pattern"}
    n = PatternNote.model_validate(data)
    assert n.type is NoteType.PATTERN


def test_unknown_field_rejected():
    data = {**VALID_BASE, "made_up_field": "boom"}
    with pytest.raises(ValidationError):
        ConceptNote.model_validate(data)


def test_missing_required_rejected():
    bad = {k: v for k, v in VALID_BASE.items() if k != "title"}
    with pytest.raises(ValidationError, match="title"):
        ConceptNote.model_validate(bad)


def test_note_from_dict_dispatches_by_type():
    n = note_from_dict(VALID_BASE)
    assert isinstance(n, ConceptNote)


def test_note_from_dict_decision():
    data = {**VALID_BASE, "id": "synchro-adr-0001", "type": "decision", "project": "synchro"}
    n = note_from_dict(data)
    assert isinstance(n, DecisionNote)


def test_note_from_dict_unknown_type_raises():
    bad = {**VALID_BASE, "type": "alien"}
    with pytest.raises(ValueError, match="unknown note type"):
        note_from_dict(bad)


def test_id_must_match_type_prefix():
    bad = {**VALID_BASE, "id": "shared-adr-jwt"}  # adr prefix but type=concept
    with pytest.raises(ValidationError, match="id.*does not match type"):
        ConceptNote.model_validate(bad)


def test_id_scope_must_match_project():
    bad = {**VALID_BASE, "id": "synchro-concept-jwt", "project": "shared"}
    with pytest.raises(ValidationError, match="id.*scope.*project"):
        ConceptNote.model_validate(bad)


def test_note_from_dict_returns_correct_subclass_for_each_type():
    """note_from_dict must dispatch to the right subclass for every NoteType."""
    cases = [
        ({"id": "shared-edge-x", "type": "edge-case", "project": "shared"}, EdgeCaseNote),
        ({"id": "shared-anti-x", "type": "anti-pattern", "project": "shared"}, AntiPatternNote),
        ({"id": "shared-pattern-x", "type": "pattern", "project": "shared"}, PatternNote),
        (
            {
                "id": "shared-reg-x",
                "type": "regulation",
                "project": "shared",
                "jurisdiction": "EU",
                "effective_date": date(2026, 1, 1),
            },
            RegulationNote,
        ),
    ]
    for overrides, expected_cls in cases:
        data = {**VALID_BASE, **overrides}
        assert isinstance(note_from_dict(data), expected_cls)
