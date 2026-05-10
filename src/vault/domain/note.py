from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from vault.domain.note_id import NoteId
from vault.domain.note_type import ID_PREFIX, NoteType
from vault.domain.source import Source
from vault.domain.status import Status


class BaseNote(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=False)

    id: str = Field(min_length=1)
    type: NoteType
    title: str = Field(min_length=1)
    status: Status
    tags: list[str] = Field(default_factory=list)
    created_at: date
    updated_at: date
    project: str = Field(min_length=1)
    source: Source
    schema_version: str = "1.0"
    related: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_id_consistency(self) -> "BaseNote":
        nid = NoteId.parse(self.id)
        if nid.type is not self.type:
            expected = ID_PREFIX[self.type]
            raise ValueError(
                f"id {self.id!r} does not match type {self.type.value!r} "
                f"(expected prefix '{expected}')"
            )
        if nid.scope != self.project:
            raise ValueError(
                f"id {self.id!r} scope {nid.scope!r} does not match project {self.project!r}"
            )
        return self


class ConceptNote(BaseNote):
    type: Literal[NoteType.CONCEPT] = NoteType.CONCEPT


class DecisionNote(BaseNote):
    type: Literal[NoteType.DECISION] = NoteType.DECISION
    supersedes: list[str] = Field(default_factory=list)
    superseded_by: str | None = None


class EdgeCaseNote(BaseNote):
    type: Literal[NoteType.EDGE_CASE] = NoteType.EDGE_CASE
    triggers: list[str] = Field(default_factory=list)


class AntiPatternNote(BaseNote):
    type: Literal[NoteType.ANTI_PATTERN] = NoteType.ANTI_PATTERN
    alternative_id: str | None = None


class RegulationNote(BaseNote):
    type: Literal[NoteType.REGULATION] = NoteType.REGULATION
    jurisdiction: str = Field(min_length=1)
    effective_date: date


class PatternNote(BaseNote):
    type: Literal[NoteType.PATTERN] = NoteType.PATTERN


_TYPE_TO_MODEL: dict[NoteType, type[BaseNote]] = {
    NoteType.CONCEPT: ConceptNote,
    NoteType.DECISION: DecisionNote,
    NoteType.EDGE_CASE: EdgeCaseNote,
    NoteType.ANTI_PATTERN: AntiPatternNote,
    NoteType.REGULATION: RegulationNote,
    NoteType.PATTERN: PatternNote,
}


def note_from_dict(data: dict[str, Any]) -> BaseNote:
    raw_type = data.get("type")
    try:
        note_type = NoteType(raw_type)
    except (ValueError, TypeError) as e:
        raise ValueError(f"unknown note type: {raw_type!r}") from e
    model = _TYPE_TO_MODEL[note_type]
    return model.model_validate(data)
