from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class SourceType(StrEnum):
    MANUAL = "manual"
    REVERSE_AGENT = "reverse-agent"
    FORWARD_AGENT = "forward-agent"


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str = Field(min_length=1)
    url: str | None = None
    commit: str | None = None
    file_path: str | None = None


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: SourceType
    evidence: list[Evidence] = Field(default_factory=list)
