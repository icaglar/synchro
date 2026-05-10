import pytest
from pydantic import ValidationError

from vault.domain.source import Evidence, Source, SourceType


def test_source_manual_no_evidence():
    s = Source(type=SourceType.MANUAL)
    assert s.type is SourceType.MANUAL
    assert s.evidence == []


def test_source_with_evidence():
    s = Source(
        type=SourceType.REVERSE_AGENT,
        evidence=[Evidence(file_path="src/auth/jwt.ts", note="rotation logic at L42-89")],
    )
    assert s.evidence[0].file_path == "src/auth/jwt.ts"


def test_evidence_requires_note():
    with pytest.raises(ValidationError):
        Evidence()  # type: ignore[call-arg]


def test_evidence_url_optional():
    e = Evidence(note="see ADR")
    assert e.url is None
    assert e.commit is None
    assert e.file_path is None


def test_source_type_values():
    assert SourceType("manual") is SourceType.MANUAL
    assert SourceType("reverse-agent") is SourceType.REVERSE_AGENT
    assert SourceType("forward-agent") is SourceType.FORWARD_AGENT


def test_source_rejects_unknown_type():
    with pytest.raises(ValidationError):
        Source(type="alien")  # type: ignore[arg-type]
