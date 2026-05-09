import pytest

from vault.domain.note_type import FOLDER, ID_PREFIX, NoteType


@pytest.mark.parametrize(
    "note_type, prefix, folder",
    [
        (NoteType.CONCEPT, "concept", "concepts"),
        (NoteType.DECISION, "adr", "decisions"),
        (NoteType.EDGE_CASE, "edge", "edge-cases"),
        (NoteType.ANTI_PATTERN, "anti", "anti-patterns"),
        (NoteType.REGULATION, "reg", "regulations"),
        (NoteType.PATTERN, "pattern", "patterns"),
    ],
)
def test_note_type_mappings(note_type: NoteType, prefix: str, folder: str):
    assert ID_PREFIX[note_type] == prefix
    assert FOLDER[note_type] == folder


def test_all_types_have_mappings():
    assert set(ID_PREFIX) == set(NoteType)
    assert set(FOLDER) == set(NoteType)


def test_id_prefixes_are_unique():
    assert len(set(ID_PREFIX.values())) == len(ID_PREFIX)
