import pytest

from vault.domain.note_id import NoteId, next_decision_number, slugify
from vault.domain.note_type import NoteType


def test_noteid_str_roundtrip():
    nid = NoteId(scope="synchro", type=NoteType.DECISION, suffix="0007")
    assert str(nid) == "synchro-adr-0007"


def test_noteid_parse_decision():
    nid = NoteId.parse("synchro-adr-0007")
    assert nid.scope == "synchro"
    assert nid.type is NoteType.DECISION
    assert nid.suffix == "0007"


def test_noteid_parse_concept():
    nid = NoteId.parse("shared-concept-jwt")
    assert nid.scope == "shared"
    assert nid.type is NoteType.CONCEPT
    assert nid.suffix == "jwt"


@pytest.mark.parametrize(
    "raw, expected_type, expected_suffix",
    [
        ("shared-edge-token-rotation-race", NoteType.EDGE_CASE, "token-rotation-race"),
        ("synchro-anti-long-jwt", NoteType.ANTI_PATTERN, "long-jwt"),
        ("shared-reg-gdpr-art-30", NoteType.REGULATION, "gdpr-art-30"),
        ("shared-pattern-token-rotation", NoteType.PATTERN, "token-rotation"),
    ],
)
def test_noteid_parse_all_types(raw: str, expected_type: NoteType, expected_suffix: str):
    nid = NoteId.parse(raw)
    assert nid.type is expected_type
    assert nid.suffix == expected_suffix


def test_noteid_parse_invalid_raises():
    with pytest.raises(ValueError, match="unparseable"):
        NoteId.parse("not-a-real-id")


def test_noteid_is_hashable_and_frozen():
    nid = NoteId(scope="s", type=NoteType.CONCEPT, suffix="x")
    s = {nid}  # hashable
    assert len(s) == 1
    with pytest.raises(AttributeError):
        nid.scope = "other"  # frozen


def test_slugify_basic():
    assert slugify("JWT (JSON Web Token)") == "jwt-json-web-token"


def test_slugify_strips_edges():
    assert slugify("---hello---") == "hello"


def test_slugify_truncates():
    long = "a" * 100
    assert len(slugify(long)) == 60


def test_slugify_truncates_without_trailing_dash():
    title = "x" * 59 + " y"  # would yield 'xxxx...x-y' truncated mid-suffix
    result = slugify(title)
    assert not result.endswith("-")
    assert len(result) <= 60


def test_next_decision_number_empty():
    assert next_decision_number([]) == "0001"


def test_next_decision_number_increments():
    existing = ["synchro-adr-0001", "synchro-adr-0007", "synchro-adr-0003"]
    assert next_decision_number(existing) == "0008"


def test_next_decision_number_ignores_non_decision_ids():
    existing = ["synchro-concept-jwt", "synchro-adr-0002"]
    assert next_decision_number(existing) == "0003"


def test_noteid_parse_prefix_in_suffix():
    # Prefix token appearing again inside the suffix must not confuse the parser.
    nid = NoteId.parse("shared-concept-another-concept-thing")
    assert nid.scope == "shared"
    assert nid.type is NoteType.CONCEPT
    assert nid.suffix == "another-concept-thing"
