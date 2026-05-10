from enum import StrEnum


class NoteType(StrEnum):
    CONCEPT = "concept"
    DECISION = "decision"
    EDGE_CASE = "edge-case"
    ANTI_PATTERN = "anti-pattern"
    REGULATION = "regulation"
    PATTERN = "pattern"


ID_PREFIX: dict[NoteType, str] = {
    NoteType.CONCEPT: "concept",
    NoteType.DECISION: "adr",
    NoteType.EDGE_CASE: "edge",
    NoteType.ANTI_PATTERN: "anti",
    NoteType.REGULATION: "reg",
    NoteType.PATTERN: "pattern",
}


FOLDER: dict[NoteType, str] = {
    NoteType.CONCEPT: "concepts",
    NoteType.DECISION: "decisions",
    NoteType.EDGE_CASE: "edge-cases",
    NoteType.ANTI_PATTERN: "anti-patterns",
    NoteType.REGULATION: "regulations",
    NoteType.PATTERN: "patterns",
}
