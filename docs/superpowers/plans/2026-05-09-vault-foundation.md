# Vault Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Vault Foundation CLI — a Python tool that creates, validates, lists, links, and promotes atomic knowledge notes across a hybrid (shared + project-local) vault topology.

**Architecture:** DDD-layered Python package (`domain` → `infrastructure` → `application` → `cli`). pydantic v2 models per note type with strict frontmatter validation and soft body validation. Hybrid vault resolution via a `.vault-root` marker walking up from cwd, with shared-vault location read from a TOML config.

**Tech Stack:** Python 3.11+, uv, pipx, pydantic v2, typer, python-frontmatter, rich, tomllib (stdlib), pytest, ruff.

**Spec:** [docs/superpowers/specs/2026-05-09-vault-foundation-design.md](../specs/2026-05-09-vault-foundation-design.md)

---

## File Structure

| Path | Responsibility |
|------|---------------|
| `pyproject.toml` | Project metadata, deps, ruff/pytest config, `vault` entrypoint |
| `src/vault/__init__.py` | Package marker, version |
| `src/vault/domain/status.py` | `Status` enum |
| `src/vault/domain/note_type.py` | `NoteType` enum + `ID_PREFIX` + `FOLDER` mappings |
| `src/vault/domain/note_id.py` | `NoteId` value object, `slugify()`, `next_decision_number()` helpers |
| `src/vault/domain/source.py` | `Source` and `Evidence` pydantic models |
| `src/vault/domain/note.py` | `BaseNote` + 6 type-specific note models, `note_from_dict()` factory |
| `src/vault/infrastructure/frontmatter.py` | YAML frontmatter parse/serialize round-trip |
| `src/vault/infrastructure/filesystem.py` | Vault tree walking, read/write note files |
| `src/vault/infrastructure/config.py` | Global + project TOML config loader |
| `src/vault/application/resolver.py` | Hybrid vault resolution from cwd + config |
| `src/vault/application/initializer.py` | `vault init` business logic |
| `src/vault/application/creator.py` | `vault new` (ID generation, collision check, staging write) |
| `src/vault/application/lister.py` | `vault list` and `vault show` |
| `src/vault/application/validator.py` | Schema + cross-ref validation |
| `src/vault/application/linker.py` | `vault link` and `vault unlink` (bidirectional) |
| `src/vault/application/editor.py` | `vault edit` (open `$EDITOR` or skip) |
| `src/vault/application/promoter.py` | `vault promote` (staging → typed folder) |
| `src/vault/cli/main.py` | typer entrypoint, all 11 command bindings |
| `tests/conftest.py` | Shared pytest fixtures (tmp vault, sample notes) |
| `tests/domain/...` | Unit tests per domain module |
| `tests/infrastructure/...` | I/O tests with `tmp_path` |
| `tests/application/...` | Service tests with fixture vaults |
| `tests/cli/...` | End-to-end CLI tests via `CliRunner` |
| `tests/fixtures/example_vault/` | Reference shared+project vault with one valid + one invalid note per type |
| `README.md` | Install + 5-minute quickstart |
| `.github/workflows/ci.yml` | pytest + ruff |

---

## Task 1: Project Bootstrap

**Files:**
- Create: `pyproject.toml`
- Create: `src/vault/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/test_smoke.py`
- Create: `.gitignore`

- [ ] **Step 1: Write `.gitignore`**

```gitignore
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
.coverage
coverage.xml
htmlcov/
dist/
build/
*.egg-info/
.venv/
venv/
.env
```

- [ ] **Step 2: Write `pyproject.toml`**

```toml
[project]
name = "vault-cli"
version = "0.1.0"
description = "Atomic note vault for codified engineering knowledge"
readme = "README.md"
requires-python = ">=3.11"
license = { text = "MIT" }
dependencies = [
  "pydantic>=2.5",
  "typer>=0.12",
  "python-frontmatter>=1.1",
  "rich>=13.7",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.0",
  "pytest-cov>=4.1",
  "ruff>=0.4",
]

[project.scripts]
vault = "vault.cli.main:app"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/vault"]

[tool.ruff]
target-version = "py311"
line-length = 100
src = ["src", "tests"]

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "N", "SIM"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-v --tb=short --strict-markers"
pythonpath = ["src"]
```

- [ ] **Step 3: Write `src/vault/__init__.py`**

```python
__version__ = "0.1.0"
```

- [ ] **Step 4: Write `tests/__init__.py`**

```python
```

(Empty file — marks the test package.)

- [ ] **Step 5: Write the failing smoke test `tests/test_smoke.py`**

```python
import vault


def test_package_imports():
    assert vault.__version__ == "0.1.0"
```

- [ ] **Step 6: Install and run**

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest tests/test_smoke.py -v
```

Expected: `tests/test_smoke.py::test_package_imports PASSED`.

- [ ] **Step 7: Verify ruff is clean**

```bash
ruff check .
ruff format --check .
```

Expected: no errors. If `ruff format --check` fails, run `ruff format .` once and re-check.

- [ ] **Step 8: Commit**

```bash
git add pyproject.toml .gitignore src/vault/__init__.py tests/__init__.py tests/test_smoke.py
git commit -m "chore: bootstrap vault-cli Python package skeleton"
```

---

## Task 2: Domain Enums (Status + NoteType)

**Files:**
- Create: `src/vault/domain/__init__.py`
- Create: `src/vault/domain/status.py`
- Create: `src/vault/domain/note_type.py`
- Create: `tests/domain/__init__.py`
- Create: `tests/domain/test_status.py`
- Create: `tests/domain/test_note_type.py`

- [ ] **Step 1: Create empty package markers**

```bash
mkdir -p src/vault/domain tests/domain
touch src/vault/domain/__init__.py tests/domain/__init__.py
```

- [ ] **Step 2: Write the failing tests**

`tests/domain/test_status.py`:

```python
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
```

`tests/domain/test_note_type.py`:

```python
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
```

- [ ] **Step 3: Run tests to verify they fail**

```bash
pytest tests/domain -v
```

Expected: `ModuleNotFoundError` for `vault.domain.status` and `vault.domain.note_type`.

- [ ] **Step 4: Implement `src/vault/domain/status.py`**

```python
from enum import StrEnum


class Status(StrEnum):
    DRAFT = "draft"
    PROPOSED = "proposed"
    VALIDATED = "validated"
    DEPRECATED = "deprecated"
    SUPERSEDED = "superseded"
```

- [ ] **Step 5: Implement `src/vault/domain/note_type.py`**

```python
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
```

- [ ] **Step 6: Run tests to verify they pass**

```bash
pytest tests/domain -v
```

Expected: all enum tests PASS.

- [ ] **Step 7: Commit**

```bash
git add src/vault/domain tests/domain
git commit -m "feat(domain): add Status and NoteType enums with prefix/folder maps"
```

---

## Task 3: NoteId Value Object

**Files:**
- Create: `src/vault/domain/note_id.py`
- Create: `tests/domain/test_note_id.py`

- [ ] **Step 1: Write the failing tests**

`tests/domain/test_note_id.py`:

```python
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
    {nid}  # hashable
    with pytest.raises(Exception):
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/domain/test_note_id.py -v
```

Expected: `ModuleNotFoundError`.

- [ ] **Step 3: Implement `src/vault/domain/note_id.py`**

```python
import re
from dataclasses import dataclass
from typing import Iterable

from vault.domain.note_type import ID_PREFIX, NoteType

_SLUG_RE = re.compile(r"[^a-z0-9]+")
_DECISION_SUFFIX_RE = re.compile(r"^(\d{4})$")
_PREFIX_TO_TYPE: dict[str, NoteType] = {prefix: nt for nt, prefix in ID_PREFIX.items()}


@dataclass(frozen=True)
class NoteId:
    scope: str
    type: NoteType
    suffix: str

    def __str__(self) -> str:
        return f"{self.scope}-{ID_PREFIX[self.type]}-{self.suffix}"

    @classmethod
    def parse(cls, raw: str) -> "NoteId":
        # Try each prefix from longest to shortest to handle overlap-free matching.
        for prefix in sorted(_PREFIX_TO_TYPE, key=len, reverse=True):
            marker = f"-{prefix}-"
            idx = raw.find(marker)
            if idx <= 0:
                continue
            scope = raw[:idx]
            suffix = raw[idx + len(marker):]
            if not scope or not suffix:
                continue
            return cls(scope=scope, type=_PREFIX_TO_TYPE[prefix], suffix=suffix)
        raise ValueError(f"unparseable NoteId: {raw!r}")


def slugify(title: str, max_len: int = 60) -> str:
    s = _SLUG_RE.sub("-", title.lower()).strip("-")
    return s[:max_len].rstrip("-")


def next_decision_number(existing_ids: Iterable[str]) -> str:
    highest = 0
    for raw in existing_ids:
        try:
            nid = NoteId.parse(raw)
        except ValueError:
            continue
        if nid.type is not NoteType.DECISION:
            continue
        m = _DECISION_SUFFIX_RE.match(nid.suffix)
        if m:
            highest = max(highest, int(m.group(1)))
    return f"{highest + 1:04d}"
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/domain/test_note_id.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/vault/domain/note_id.py tests/domain/test_note_id.py
git commit -m "feat(domain): add NoteId value object with parse/slugify/next-number"
```

---

## Task 4: Source and Evidence Models

**Files:**
- Create: `src/vault/domain/source.py`
- Create: `tests/domain/test_source.py`

- [ ] **Step 1: Write the failing tests**

`tests/domain/test_source.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/domain/test_source.py -v
```

Expected: `ModuleNotFoundError`.

- [ ] **Step 3: Implement `src/vault/domain/source.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/domain/test_source.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/vault/domain/source.py tests/domain/test_source.py
git commit -m "feat(domain): add Source and Evidence pydantic models"
```

---

## Task 5: Note Models (BaseNote + 6 type-specific)

**Files:**
- Create: `src/vault/domain/note.py`
- Create: `tests/domain/test_note.py`

- [ ] **Step 1: Write the failing tests**

`tests/domain/test_note.py`:

```python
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
    data = {**VALID_BASE, "id": "synchro-adr-0007", "type": "decision", "project": "synchro",
            "supersedes": ["synchro-adr-0003"], "superseded_by": None}
    n = DecisionNote.model_validate(data)
    assert n.supersedes == ["synchro-adr-0003"]
    assert n.superseded_by is None


def test_edge_case_note_triggers():
    data = {**VALID_BASE, "id": "synchro-edge-race", "type": "edge-case",
            "project": "synchro", "triggers": ["concurrent refresh"]}
    n = EdgeCaseNote.model_validate(data)
    assert n.triggers == ["concurrent refresh"]


def test_anti_pattern_alternative():
    data = {**VALID_BASE, "id": "shared-anti-long-jwt", "type": "anti-pattern",
            "alternative_id": "shared-pattern-token-rotation"}
    n = AntiPatternNote.model_validate(data)
    assert n.alternative_id == "shared-pattern-token-rotation"


def test_regulation_required_fields():
    data = {**VALID_BASE, "id": "shared-reg-gdpr-30", "type": "regulation",
            "jurisdiction": "EU", "effective_date": date(2018, 5, 25)}
    n = RegulationNote.model_validate(data)
    assert n.jurisdiction == "EU"


def test_regulation_missing_jurisdiction_fails():
    data = {**VALID_BASE, "id": "shared-reg-x", "type": "regulation",
            "effective_date": date(2026, 1, 1)}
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
    data = {**VALID_BASE, "id": "synchro-adr-0001", "type": "decision",
            "project": "synchro"}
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/domain/test_note.py -v
```

Expected: `ModuleNotFoundError`.

- [ ] **Step 3: Implement `src/vault/domain/note.py`**

```python
from datetime import date
from typing import Any, ClassVar, Literal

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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/domain/test_note.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/vault/domain/note.py tests/domain/test_note.py
git commit -m "feat(domain): add BaseNote and 6 type-specific note models"
```

---

## Task 6: Frontmatter Parser

**Files:**
- Create: `src/vault/infrastructure/__init__.py`
- Create: `src/vault/infrastructure/frontmatter.py`
- Create: `tests/infrastructure/__init__.py`
- Create: `tests/infrastructure/test_frontmatter.py`

- [ ] **Step 1: Create package markers**

```bash
mkdir -p src/vault/infrastructure tests/infrastructure
touch src/vault/infrastructure/__init__.py tests/infrastructure/__init__.py
```

- [ ] **Step 2: Write the failing tests**

`tests/infrastructure/test_frontmatter.py`:

```python
from datetime import date

import pytest

from vault.infrastructure.frontmatter import (
    FrontmatterParseError,
    dump_note,
    load_note,
)

SAMPLE = """---
id: shared-concept-jwt
type: concept
title: JWT
status: validated
tags: [auth]
created_at: 2026-05-09
updated_at: 2026-05-09
project: shared
source:
  type: manual
  evidence: []
schema_version: "1.0"
related: []
---

## Definition
A token format.
"""


def test_load_note_returns_metadata_and_body():
    note = load_note(SAMPLE)
    assert note.metadata["id"] == "shared-concept-jwt"
    assert note.metadata["created_at"] == date(2026, 5, 9)
    assert "## Definition" in note.body


def test_dump_note_roundtrip():
    parsed = load_note(SAMPLE)
    dumped = dump_note(parsed.metadata, parsed.body)
    again = load_note(dumped)
    assert again.metadata == parsed.metadata
    assert again.body.strip() == parsed.body.strip()


def test_load_note_rejects_missing_frontmatter():
    with pytest.raises(FrontmatterParseError):
        load_note("just a body, no frontmatter")


def test_dump_preserves_field_order():
    metadata = {"id": "x", "type": "concept", "title": "T"}
    out = dump_note(metadata, "body")
    # First non-delimiter line should be 'id:'
    lines = [ln for ln in out.splitlines() if ln and ln != "---"]
    assert lines[0].startswith("id:")
```

- [ ] **Step 3: Run tests to verify they fail**

```bash
pytest tests/infrastructure/test_frontmatter.py -v
```

Expected: `ModuleNotFoundError`.

- [ ] **Step 4: Implement `src/vault/infrastructure/frontmatter.py`**

```python
from dataclasses import dataclass
from typing import Any

import frontmatter
import yaml


class FrontmatterParseError(Exception):
    pass


@dataclass
class ParsedNote:
    metadata: dict[str, Any]
    body: str


def load_note(text: str) -> ParsedNote:
    if not text.lstrip().startswith("---"):
        raise FrontmatterParseError("missing YAML frontmatter delimiter '---'")
    try:
        post = frontmatter.loads(text)
    except yaml.YAMLError as e:
        raise FrontmatterParseError(f"invalid YAML frontmatter: {e}") from e
    if not post.metadata:
        raise FrontmatterParseError("empty or missing frontmatter")
    return ParsedNote(metadata=dict(post.metadata), body=post.content)


def dump_note(metadata: dict[str, Any], body: str) -> str:
    yaml_text = yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True).rstrip()
    return f"---\n{yaml_text}\n---\n\n{body.lstrip()}\n"
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
pytest tests/infrastructure/test_frontmatter.py -v
```

Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add src/vault/infrastructure tests/infrastructure
git commit -m "feat(infra): add frontmatter parser with round-trip"
```

---

## Task 7: Filesystem Layer

**Files:**
- Create: `src/vault/infrastructure/filesystem.py`
- Create: `tests/infrastructure/test_filesystem.py`

- [ ] **Step 1: Write the failing tests**

`tests/infrastructure/test_filesystem.py`:

```python
from pathlib import Path

import pytest

from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import (
    NoteFile,
    VaultLayout,
    list_note_files,
    read_note_file,
    vault_root_marker,
    write_note_file,
)


@pytest.fixture
def tmp_vault(tmp_path: Path) -> Path:
    root = tmp_path / "vault"
    layout = VaultLayout(root)
    layout.scaffold()
    return root


def test_scaffold_creates_all_folders(tmp_vault: Path):
    for folder in ("concepts", "decisions", "edge-cases", "anti-patterns",
                   "regulations", "patterns"):
        assert (tmp_vault / folder).is_dir()
    assert (tmp_vault / "meta" / "staging").is_dir()
    assert (tmp_vault / vault_root_marker()).exists()


def test_write_and_read_note(tmp_vault: Path):
    body = "## Definition\nA token."
    metadata = {
        "id": "shared-concept-jwt",
        "type": "concept",
        "title": "JWT",
        "status": "validated",
        "tags": [],
        "created_at": "2026-05-09",
        "updated_at": "2026-05-09",
        "project": "shared",
        "source": {"type": "manual", "evidence": []},
        "schema_version": "1.0",
        "related": [],
    }
    target = tmp_vault / "concepts" / "jwt.md"
    write_note_file(target, metadata, body)
    nf = read_note_file(target)
    assert nf.metadata["id"] == "shared-concept-jwt"
    assert "## Definition" in nf.body


def test_list_note_files_finds_all_md(tmp_vault: Path):
    (tmp_vault / "concepts" / "a.md").write_text("---\nid: x\n---\nbody\n")
    (tmp_vault / "decisions" / "b.md").write_text("---\nid: y\n---\nbody\n")
    (tmp_vault / "decisions" / "ignore.txt").write_text("not a note")
    files = sorted(p.name for p in list_note_files(tmp_vault))
    assert files == ["a.md", "b.md"]


def test_list_note_files_filtered_by_type(tmp_vault: Path):
    (tmp_vault / "concepts" / "a.md").write_text("---\nid: x\n---\n\nbody\n")
    (tmp_vault / "decisions" / "b.md").write_text("---\nid: y\n---\n\nbody\n")
    files = list_note_files(tmp_vault, note_type=NoteType.CONCEPT)
    names = [p.name for p in files]
    assert names == ["a.md"]


def test_write_refuses_overwrite_without_flag(tmp_vault: Path):
    target = tmp_vault / "concepts" / "x.md"
    write_note_file(target, {"id": "x"}, "body")
    with pytest.raises(FileExistsError):
        write_note_file(target, {"id": "x"}, "body")


def test_note_file_dataclass(tmp_vault: Path):
    target = tmp_vault / "concepts" / "x.md"
    write_note_file(target, {"id": "x"}, "body")
    nf = read_note_file(target)
    assert isinstance(nf, NoteFile)
    assert nf.path == target
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/infrastructure/test_filesystem.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement `src/vault/infrastructure/filesystem.py`**

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from vault.domain.note_type import FOLDER, NoteType
from vault.infrastructure.frontmatter import dump_note, load_note

_MARKER = ".vault-root"
_STAGING = ("meta", "staging")


def vault_root_marker() -> str:
    return _MARKER


@dataclass
class NoteFile:
    path: Path
    metadata: dict[str, Any]
    body: str


@dataclass
class VaultLayout:
    root: Path

    def scaffold(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        for folder in FOLDER.values():
            (self.root / folder).mkdir(exist_ok=True)
        (self.root / _STAGING[0] / _STAGING[1]).mkdir(parents=True, exist_ok=True)
        (self.root / _MARKER).touch()

    def folder_for(self, note_type: NoteType) -> Path:
        return self.root / FOLDER[note_type]

    def staging(self) -> Path:
        return self.root / _STAGING[0] / _STAGING[1]


def write_note_file(path: Path, metadata: dict[str, Any], body: str) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing note: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_note(metadata, body), encoding="utf-8")


def read_note_file(path: Path) -> NoteFile:
    text = path.read_text(encoding="utf-8")
    parsed = load_note(text)
    return NoteFile(path=path, metadata=parsed.metadata, body=parsed.body)


def list_note_files(
    root: Path, note_type: NoteType | None = None, include_staging: bool = False
) -> list[Path]:
    folders: list[Path]
    if note_type is not None:
        folders = [root / FOLDER[note_type]]
    else:
        folders = [root / f for f in FOLDER.values()]
    if include_staging:
        folders.append(root / _STAGING[0] / _STAGING[1])
    out: list[Path] = []
    for folder in folders:
        if folder.is_dir():
            out.extend(sorted(folder.glob("*.md")))
    return out


def walk_vault_files(root: Path) -> Iterator[Path]:
    for folder in [*FOLDER.values(), f"{_STAGING[0]}/{_STAGING[1]}"]:
        for p in (root / folder).glob("*.md") if (root / folder).is_dir() else []:
            yield p
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/infrastructure/test_filesystem.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/vault/infrastructure/filesystem.py tests/infrastructure/test_filesystem.py
git commit -m "feat(infra): add filesystem layer (scaffold, read/write, list)"
```

---

## Task 8: Config Loader

**Files:**
- Create: `src/vault/infrastructure/config.py`
- Create: `tests/infrastructure/test_config.py`

- [ ] **Step 1: Write the failing tests**

`tests/infrastructure/test_config.py`:

```python
from pathlib import Path

import pytest

from vault.infrastructure.config import (
    ConfigError,
    GlobalConfig,
    ProjectConfig,
    load_global_config,
    load_project_config,
)


def test_global_config_defaults_when_file_missing(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg = load_global_config(cfg_path)
    assert cfg.shared_path == Path("~/vault").expanduser()
    assert cfg.editor == "$EDITOR"
    assert cfg.default_scope == "project"


def test_global_config_reads_toml(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text(
        'shared_path = "~/notes"\neditor = "vim"\ndefault_scope = "shared"\n'
    )
    cfg = load_global_config(cfg_path)
    assert cfg.shared_path == Path("~/notes").expanduser()
    assert cfg.editor == "vim"
    assert cfg.default_scope == "shared"


def test_global_config_rejects_invalid_default_scope(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text('default_scope = "alien"\n')
    with pytest.raises(ConfigError, match="default_scope"):
        load_global_config(cfg_path)


def test_project_config_reads_name(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text('name = "synchro"\n')
    cfg = load_project_config(cfg_path)
    assert cfg.name == "synchro"


def test_project_config_missing_uses_dirname(tmp_path: Path):
    project_root = tmp_path / "my-repo"
    project_root.mkdir()
    cfg = load_project_config(project_root / ".vault" / "config.toml")
    assert cfg.name == "my-repo"


def test_project_config_rejects_empty_name(tmp_path: Path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text('name = ""\n')
    with pytest.raises(ConfigError, match="name"):
        load_project_config(cfg_path)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/infrastructure/test_config.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement `src/vault/infrastructure/config.py`**

```python
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Scope = Literal["shared", "project"]


class ConfigError(Exception):
    pass


@dataclass
class GlobalConfig:
    shared_path: Path
    editor: str
    default_scope: Scope


@dataclass
class ProjectConfig:
    name: str


def load_global_config(path: Path) -> GlobalConfig:
    if not path.exists():
        return GlobalConfig(
            shared_path=Path("~/vault").expanduser(),
            editor="$EDITOR",
            default_scope="project",
        )
    with path.open("rb") as f:
        data = tomllib.load(f)
    shared_raw = data.get("shared_path", "~/vault")
    editor = data.get("editor", "$EDITOR")
    scope = data.get("default_scope", "project")
    if scope not in ("shared", "project"):
        raise ConfigError(f"default_scope must be 'shared' or 'project', got {scope!r}")
    return GlobalConfig(
        shared_path=Path(shared_raw).expanduser(),
        editor=editor,
        default_scope=scope,
    )


def load_project_config(path: Path) -> ProjectConfig:
    if not path.exists():
        # Default name = parent directory of .vault/config.toml's parent
        # path is .../<repo>/.vault/config.toml; we want <repo> dirname
        repo_dir = path.parent.parent if path.parent.name == ".vault" else path.parent
        return ProjectConfig(name=repo_dir.name)
    with path.open("rb") as f:
        data = tomllib.load(f)
    name = data.get("name", "")
    if not isinstance(name, str) or not name.strip():
        raise ConfigError("project config field 'name' must be a non-empty string")
    return ProjectConfig(name=name.strip())
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/infrastructure/test_config.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/vault/infrastructure/config.py tests/infrastructure/test_config.py
git commit -m "feat(infra): add global + project config loader"
```

---

## Task 9: Resolver (Hybrid Vault Resolution)

**Files:**
- Create: `src/vault/application/__init__.py`
- Create: `src/vault/application/resolver.py`
- Create: `tests/application/__init__.py`
- Create: `tests/application/test_resolver.py`

- [ ] **Step 1: Create package markers**

```bash
mkdir -p src/vault/application tests/application
touch src/vault/application/__init__.py tests/application/__init__.py
```

- [ ] **Step 2: Write the failing tests**

`tests/application/test_resolver.py`:

```python
from pathlib import Path

import pytest

from vault.application.resolver import (
    ResolutionError,
    Resolved,
    find_project_vault,
    resolve,
)
from vault.infrastructure.filesystem import VaultLayout


@pytest.fixture
def shared_vault(tmp_path: Path) -> Path:
    root = tmp_path / "shared-vault"
    VaultLayout(root).scaffold()
    return root


@pytest.fixture
def project_vault(tmp_path: Path) -> Path:
    repo = tmp_path / "myrepo"
    (repo / "src").mkdir(parents=True)
    project_root = repo / ".vault"
    VaultLayout(project_root).scaffold()
    (project_root / "config.toml").write_text('name = "myrepo"\n')
    return repo


def test_find_project_vault_walks_up(project_vault: Path):
    deep = project_vault / "src"
    found = find_project_vault(deep)
    assert found == project_vault / ".vault"


def test_find_project_vault_returns_none_when_absent(tmp_path: Path):
    assert find_project_vault(tmp_path) is None


def test_resolve_with_project_and_shared(shared_vault: Path, project_vault: Path):
    res = resolve(
        cwd=project_vault / "src",
        shared_path=shared_vault,
        scope_override=None,
        default_scope="project",
    )
    assert isinstance(res, Resolved)
    assert res.shared_root == shared_vault
    assert res.project_root == project_vault / ".vault"
    assert res.project_name == "myrepo"
    assert res.active_scope == "project"


def test_resolve_falls_back_to_shared_when_no_project(shared_vault: Path, tmp_path: Path):
    res = resolve(
        cwd=tmp_path,
        shared_path=shared_vault,
        scope_override=None,
        default_scope="project",
    )
    assert res.project_root is None
    assert res.active_scope == "shared"


def test_resolve_scope_override_to_shared(shared_vault: Path, project_vault: Path):
    res = resolve(
        cwd=project_vault / "src",
        shared_path=shared_vault,
        scope_override="shared",
        default_scope="project",
    )
    assert res.active_scope == "shared"


def test_resolve_explicit_project_scope_without_project_fails(
    shared_vault: Path, tmp_path: Path
):
    with pytest.raises(ResolutionError, match="no project vault"):
        resolve(
            cwd=tmp_path,
            shared_path=shared_vault,
            scope_override="project",
            default_scope="project",
        )


def test_resolve_missing_shared_raises(tmp_path: Path):
    nonexistent = tmp_path / "missing"
    with pytest.raises(ResolutionError, match="shared vault not found"):
        resolve(
            cwd=tmp_path,
            shared_path=nonexistent,
            scope_override="shared",
            default_scope="shared",
        )
```

- [ ] **Step 3: Run tests to verify they fail**

```bash
pytest tests/application/test_resolver.py -v
```

Expected: `ImportError`.

- [ ] **Step 4: Implement `src/vault/application/resolver.py`**

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from vault.infrastructure.config import load_project_config
from vault.infrastructure.filesystem import vault_root_marker

Scope = Literal["shared", "project"]


class ResolutionError(Exception):
    pass


@dataclass
class Resolved:
    shared_root: Path
    project_root: Path | None
    project_name: str | None
    active_scope: Scope


def find_project_vault(start: Path) -> Path | None:
    marker = vault_root_marker()
    current = start.resolve()
    while True:
        candidate = current / ".vault"
        if (candidate / marker).exists():
            return candidate
        if current.parent == current:
            return None
        current = current.parent


def resolve(
    cwd: Path,
    shared_path: Path,
    scope_override: Scope | None,
    default_scope: Scope,
) -> Resolved:
    project_root = find_project_vault(cwd)
    project_name: str | None = None
    if project_root is not None:
        cfg = load_project_config(project_root / "config.toml")
        project_name = cfg.name

    active: Scope
    if scope_override is not None:
        active = scope_override
    elif project_root is not None and default_scope == "project":
        active = "project"
    else:
        active = "shared"

    if active == "project" and project_root is None:
        raise ResolutionError("no project vault found in cwd ancestry")
    if active == "shared" and not (shared_path / vault_root_marker()).exists():
        raise ResolutionError(f"shared vault not found at {shared_path}")

    return Resolved(
        shared_root=shared_path,
        project_root=project_root,
        project_name=project_name,
        active_scope=active,
    )
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
pytest tests/application/test_resolver.py -v
```

Expected: all PASS.

- [ ] **Step 6: Verify resolver branch coverage**

```bash
pytest tests/application/test_resolver.py --cov=vault.application.resolver --cov-branch --cov-report=term-missing
```

Expected: 100% branch coverage on `resolver.py` (per spec §11). If gaps appear, add tests for the uncovered branches.

- [ ] **Step 7: Commit**

```bash
git add src/vault/application/resolver.py tests/application/test_resolver.py tests/application/__init__.py src/vault/application/__init__.py
git commit -m "feat(app): add hybrid vault resolver with cwd walk-up"
```

---

## Task 10: Initializer + CLI `init` Command

**Files:**
- Create: `src/vault/application/initializer.py`
- Create: `src/vault/cli/__init__.py`
- Create: `src/vault/cli/main.py`
- Create: `tests/application/test_initializer.py`
- Create: `tests/cli/__init__.py`
- Create: `tests/cli/test_init_command.py`

- [ ] **Step 1: Create CLI package markers**

```bash
mkdir -p src/vault/cli tests/cli
touch src/vault/cli/__init__.py tests/cli/__init__.py
```

- [ ] **Step 2: Write the failing application test**

`tests/application/test_initializer.py`:

```python
from pathlib import Path

import pytest

from vault.application.initializer import (
    InitError,
    init_project_vault,
    init_shared_vault,
)
from vault.infrastructure.filesystem import vault_root_marker


def test_init_shared_creates_layout_and_config(tmp_path: Path):
    shared = tmp_path / "vault"
    config_path = tmp_path / "config" / "config.toml"
    init_shared_vault(shared_path=shared, config_path=config_path)
    assert (shared / vault_root_marker()).exists()
    assert (shared / "concepts").is_dir()
    assert (shared / "meta" / "staging").is_dir()
    assert config_path.exists()
    assert "shared_path" in config_path.read_text()


def test_init_shared_refuses_overwrite(tmp_path: Path):
    shared = tmp_path / "vault"
    config_path = tmp_path / "config.toml"
    init_shared_vault(shared, config_path)
    with pytest.raises(InitError, match="already exists"):
        init_shared_vault(shared, config_path)


def test_init_project_creates_dot_vault(tmp_path: Path):
    repo = tmp_path / "myrepo"
    repo.mkdir()
    init_project_vault(repo, project_name="myrepo")
    assert (repo / ".vault" / vault_root_marker()).exists()
    assert (repo / ".vault" / "concepts").is_dir()
    cfg_text = (repo / ".vault" / "config.toml").read_text()
    assert 'name = "myrepo"' in cfg_text


def test_init_project_default_name_from_dirname(tmp_path: Path):
    repo = tmp_path / "auto-named"
    repo.mkdir()
    init_project_vault(repo, project_name=None)
    cfg_text = (repo / ".vault" / "config.toml").read_text()
    assert 'name = "auto-named"' in cfg_text
```

- [ ] **Step 3: Run application test to verify it fails**

```bash
pytest tests/application/test_initializer.py -v
```

Expected: `ImportError`.

- [ ] **Step 4: Implement `src/vault/application/initializer.py`**

```python
from pathlib import Path

from vault.infrastructure.filesystem import VaultLayout


class InitError(Exception):
    pass


def init_shared_vault(shared_path: Path, config_path: Path) -> None:
    if shared_path.exists() and any(shared_path.iterdir()):
        raise InitError(f"shared vault path already exists and is not empty: {shared_path}")
    VaultLayout(shared_path).scaffold()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        f'shared_path = "{shared_path}"\n'
        f'editor = "$EDITOR"\n'
        f'default_scope = "project"\n'
    )


def init_project_vault(repo_root: Path, project_name: str | None) -> None:
    project_root = repo_root / ".vault"
    if project_root.exists() and any(project_root.iterdir()):
        raise InitError(f"project vault already exists at: {project_root}")
    VaultLayout(project_root).scaffold()
    name = project_name or repo_root.resolve().name
    (project_root / "config.toml").write_text(f'name = "{name}"\n')
```

- [ ] **Step 5: Run application test to verify it passes**

```bash
pytest tests/application/test_initializer.py -v
```

Expected: all PASS.

- [ ] **Step 6: Write the failing CLI test**

`tests/cli/test_init_command.py`:

```python
from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app
from vault.infrastructure.filesystem import vault_root_marker

runner = CliRunner()


def test_init_shared_command(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    result = runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    assert result.exit_code == 0, result.stdout
    assert (shared / vault_root_marker()).exists()
    assert config.exists()


def test_init_project_command(tmp_path: Path, monkeypatch):
    repo = tmp_path / "myrepo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    result = runner.invoke(app, ["init", "--project", "--name", "myrepo"])
    assert result.exit_code == 0, result.stdout
    assert (repo / ".vault" / vault_root_marker()).exists()


def test_init_requires_one_of_shared_or_project():
    result = runner.invoke(app, ["init"])
    assert result.exit_code != 0
    assert "must specify" in result.stdout.lower() or "must specify" in (result.stderr or "")
```

- [ ] **Step 7: Run CLI test to verify it fails**

```bash
pytest tests/cli/test_init_command.py -v
```

Expected: `ImportError` for `vault.cli.main`.

- [ ] **Step 8: Implement `src/vault/cli/main.py`**

```python
import os
from pathlib import Path

import typer

from vault.application.initializer import InitError, init_project_vault, init_shared_vault

app = typer.Typer(help="Atomic note vault for codified engineering knowledge")


def _global_config_path() -> Path:
    override = os.environ.get("VAULT_CONFIG_PATH")
    if override:
        return Path(override)
    return Path("~/.config/vault/config.toml").expanduser()


@app.command()
def init(
    shared: bool = typer.Option(False, "--shared", help="Initialize the central shared vault"),
    project: bool = typer.Option(False, "--project", help="Initialize a project-local .vault/"),
    path: Path | None = typer.Option(
        None, "--path", help="Shared vault path (with --shared)"
    ),
    name: str | None = typer.Option(
        None, "--name", help="Project name (with --project)"
    ),
) -> None:
    """Initialize a shared or project vault."""
    if not (shared ^ project):
        typer.echo("Error: must specify exactly one of --shared or --project", err=True)
        raise typer.Exit(code=2)
    try:
        if shared:
            target = path or Path("~/vault").expanduser()
            init_shared_vault(shared_path=target, config_path=_global_config_path())
            typer.echo(f"Initialized shared vault at {target}")
        else:
            init_project_vault(repo_root=Path.cwd(), project_name=name)
            typer.echo(f"Initialized project vault at {Path.cwd() / '.vault'}")
    except InitError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
```

- [ ] **Step 9: Run CLI test to verify it passes**

```bash
pytest tests/cli/test_init_command.py -v
```

Expected: all PASS.

- [ ] **Step 10: Commit**

```bash
git add src/vault/application/initializer.py tests/application/test_initializer.py src/vault/cli tests/cli
git commit -m "feat(cli): add 'vault init --shared|--project' command"
```

---

## Task 11: Creator + CLI `new` Command

**Files:**
- Create: `src/vault/application/creator.py`
- Create: `tests/application/test_creator.py`
- Modify: `src/vault/cli/main.py` (add `new` command)
- Create: `tests/cli/test_new_command.py`

- [ ] **Step 1: Write the failing application test**

`tests/application/test_creator.py`:

```python
from datetime import date
from pathlib import Path

import pytest

from vault.application.creator import CreateError, create_note
from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout, list_note_files, read_note_file


@pytest.fixture
def resolved(tmp_path: Path) -> Resolved:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    return Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")


def test_create_concept_writes_to_staging(resolved: Resolved):
    note_id = create_note(
        resolved=resolved,
        note_type=NoteType.CONCEPT,
        title="JWT",
        tags=["auth"],
        today=date(2026, 5, 9),
    )
    assert note_id == "shared-concept-jwt"
    files = list_note_files(resolved.shared_root, include_staging=True)
    staging_files = [f for f in files if "staging" in f.parts]
    assert len(staging_files) == 1
    nf = read_note_file(staging_files[0])
    assert nf.metadata["id"] == "shared-concept-jwt"
    assert nf.metadata["status"] == "draft"


def test_create_decision_auto_increments(resolved: Resolved):
    create_note(resolved, NoteType.DECISION, "First", [], date(2026, 5, 9))
    second = create_note(resolved, NoteType.DECISION, "Second", [], date(2026, 5, 9))
    assert second.endswith("-adr-0002")


def test_create_collision_aborts(resolved: Resolved):
    create_note(resolved, NoteType.CONCEPT, "JWT", [], date(2026, 5, 9))
    with pytest.raises(CreateError, match="collision"):
        create_note(resolved, NoteType.CONCEPT, "JWT", [], date(2026, 5, 9))


def test_create_decision_skips_collision_naturally(resolved: Resolved):
    # decisions auto-increment, so back-to-back creates never collide
    a = create_note(resolved, NoteType.DECISION, "A", [], date(2026, 5, 9))
    b = create_note(resolved, NoteType.DECISION, "B", [], date(2026, 5, 9))
    assert a != b


def test_create_uses_project_scope(tmp_path: Path):
    shared = tmp_path / "shared"
    project = tmp_path / "repo" / ".vault"
    VaultLayout(shared).scaffold()
    VaultLayout(project).scaffold()
    res = Resolved(
        shared_root=shared,
        project_root=project,
        project_name="repo",
        active_scope="project",
    )
    nid = create_note(res, NoteType.CONCEPT, "JWT", [], date(2026, 5, 9))
    assert nid == "repo-concept-jwt"
    files = list_note_files(project, include_staging=True)
    assert any("staging" in f.parts for f in files)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/application/test_creator.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement `src/vault/application/creator.py`**

```python
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from vault.application.resolver import Resolved
from vault.domain.note_id import NoteId, next_decision_number, slugify
from vault.domain.note_type import ID_PREFIX, NoteType
from vault.domain.source import Source, SourceType
from vault.domain.status import Status
from vault.infrastructure.filesystem import (
    VaultLayout,
    list_note_files,
    read_note_file,
    write_note_file,
)


class CreateError(Exception):
    pass


@dataclass
class _ScopeContext:
    root: Path
    scope_name: str


def _scope_context(resolved: Resolved) -> _ScopeContext:
    if resolved.active_scope == "shared":
        return _ScopeContext(root=resolved.shared_root, scope_name="shared")
    assert resolved.project_root is not None and resolved.project_name is not None
    return _ScopeContext(root=resolved.project_root, scope_name=resolved.project_name)


def _existing_ids(root: Path) -> list[str]:
    ids: list[str] = []
    for path in list_note_files(root, include_staging=True):
        try:
            nf = read_note_file(path)
        except Exception:
            continue
        raw = nf.metadata.get("id")
        if isinstance(raw, str):
            ids.append(raw)
    return ids


def create_note(
    resolved: Resolved,
    note_type: NoteType,
    title: str,
    tags: list[str],
    today: date,
) -> str:
    ctx = _scope_context(resolved)
    existing = _existing_ids(ctx.root)

    if note_type is NoteType.DECISION:
        suffix = next_decision_number(existing)
    else:
        suffix = slugify(title)
        if not suffix:
            raise CreateError(f"title {title!r} produces empty slug")

    nid = NoteId(scope=ctx.scope_name, type=note_type, suffix=suffix)
    nid_str = str(nid)

    if nid_str in existing:
        raise CreateError(f"id collision: {nid_str} already exists in scope {ctx.scope_name!r}")

    metadata = {
        "id": nid_str,
        "type": note_type.value,
        "title": title,
        "status": Status.DRAFT.value,
        "tags": tags,
        "created_at": today.isoformat(),
        "updated_at": today.isoformat(),
        "project": ctx.scope_name,
        "source": Source(type=SourceType.MANUAL).model_dump(mode="json"),
        "schema_version": "1.0",
        "related": [],
    }
    body = "## TODO\nFill in the body.\n"
    target = VaultLayout(ctx.root).staging() / f"{ID_PREFIX[note_type]}-{suffix}.md"
    write_note_file(target, metadata, body)
    return nid_str
```

- [ ] **Step 4: Run application test to verify it passes**

```bash
pytest tests/application/test_creator.py -v
```

Expected: all PASS.

- [ ] **Step 5: Verify creator branch coverage**

```bash
pytest tests/application/test_creator.py --cov=vault.application.creator --cov-branch --cov-report=term-missing
```

Expected: 100% branch coverage. Add tests for any missed branch.

- [ ] **Step 6: Write the failing CLI test**

`tests/cli/test_new_command.py`:

```python
from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def test_new_concept_in_shared(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app, ["new", "concept", "JWT", "--scope", "shared", "--no-editor"]
    )
    assert result.exit_code == 0, result.stdout
    assert "shared-concept-jwt" in result.stdout
    staging = shared / "meta" / "staging"
    files = list(staging.glob("*.md"))
    assert len(files) == 1


def test_new_decision_auto_numbers(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["new", "decision", "First", "--scope", "shared", "--no-editor"])
    result = runner.invoke(
        app, ["new", "decision", "Second", "--scope", "shared", "--no-editor"]
    )
    assert "shared-adr-0002" in result.stdout


def test_new_invalid_type(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["new", "alien", "X", "--scope", "shared", "--no-editor"])
    assert result.exit_code != 0
```

- [ ] **Step 7: Add `new` command to `src/vault/cli/main.py`**

Append to `src/vault/cli/main.py`:

```python
from datetime import date as _date
from typing import Annotated

from vault.application.creator import CreateError, create_note
from vault.application.resolver import ResolutionError, resolve
from vault.domain.note_type import NoteType
from vault.infrastructure.config import load_global_config


def _load_resolved(scope_override: str | None):
    cfg = load_global_config(_global_config_path())
    return resolve(
        cwd=Path.cwd(),
        shared_path=cfg.shared_path,
        scope_override=scope_override,  # type: ignore[arg-type]
        default_scope=cfg.default_scope,
    )


@app.command()
def new(
    type_: Annotated[str, typer.Argument(metavar="TYPE", help="One of the 6 note types")],
    title: Annotated[str, typer.Argument(help="Note title")],
    scope: Annotated[
        str | None, typer.Option("--scope", help="shared | project")
    ] = None,
    tags: Annotated[
        list[str] | None, typer.Option("--tag", help="Tag (repeatable)")
    ] = None,
    no_editor: Annotated[bool, typer.Option("--no-editor", help="Skip opening $EDITOR")] = False,
) -> None:
    """Create a new note in the active staging area."""
    try:
        note_type = NoteType(type_)
    except ValueError as e:
        typer.echo(f"Error: invalid type {type_!r}", err=True)
        raise typer.Exit(code=2) from e
    try:
        resolved = _load_resolved(scope)
        nid = create_note(
            resolved=resolved,
            note_type=note_type,
            title=title,
            tags=tags or [],
            today=_date.today(),
        )
    except (CreateError, ResolutionError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(nid)
    if not no_editor:
        # Editor wiring happens in Task 15; for now --no-editor is the safe path.
        pass
```

- [ ] **Step 8: Run CLI test to verify it passes**

```bash
pytest tests/cli/test_new_command.py -v
```

Expected: all PASS.

- [ ] **Step 9: Commit**

```bash
git add src/vault/application/creator.py tests/application/test_creator.py src/vault/cli/main.py tests/cli/test_new_command.py
git commit -m "feat(cli): add 'vault new' with ID generation and collision check"
```

---

## Task 12: Lister + CLI `list` and `show` Commands

**Files:**
- Create: `src/vault/application/lister.py`
- Create: `tests/application/test_lister.py`
- Modify: `src/vault/cli/main.py` (add `list` and `show`)
- Create: `tests/cli/test_list_show_commands.py`

- [ ] **Step 1: Write the failing application test**

`tests/application/test_lister.py`:

```python
from datetime import date
from pathlib import Path

import pytest

from vault.application.creator import create_note
from vault.application.lister import (
    NoteSummary,
    ShowError,
    list_notes,
    show_note,
)
from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout


@pytest.fixture
def populated(tmp_path: Path) -> Resolved:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    res = Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")
    create_note(res, NoteType.CONCEPT, "JWT", ["auth"], date(2026, 5, 9))
    create_note(res, NoteType.DECISION, "Use JWT", [], date(2026, 5, 9))
    return res


def test_list_returns_summaries(populated: Resolved):
    summaries = list_notes(populated)
    assert len(summaries) == 2
    ids = sorted(s.id for s in summaries)
    assert ids == ["shared-adr-0001", "shared-concept-jwt"]
    for s in summaries:
        assert isinstance(s, NoteSummary)
        assert s.status == "draft"


def test_list_filter_by_type(populated: Resolved):
    summaries = list_notes(populated, note_type=NoteType.CONCEPT)
    assert [s.id for s in summaries] == ["shared-concept-jwt"]


def test_list_filter_by_tag(populated: Resolved):
    summaries = list_notes(populated, tag="auth")
    assert [s.id for s in summaries] == ["shared-concept-jwt"]


def test_list_filter_by_status(populated: Resolved):
    summaries = list_notes(populated, status="validated")
    assert summaries == []


def test_show_returns_full_note(populated: Resolved):
    note = show_note(populated, "shared-concept-jwt")
    assert note.metadata["id"] == "shared-concept-jwt"
    assert "TODO" in note.body


def test_show_unknown_id_raises(populated: Resolved):
    with pytest.raises(ShowError, match="not found"):
        show_note(populated, "shared-concept-missing")
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/application/test_lister.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement `src/vault/application/lister.py`**

```python
from dataclasses import dataclass
from pathlib import Path

from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import NoteFile, list_note_files, read_note_file


class ShowError(Exception):
    pass


@dataclass
class NoteSummary:
    id: str
    type: str
    title: str
    status: str
    tags: list[str]
    project: str
    path: Path


def _scope_roots(resolved: Resolved) -> list[Path]:
    roots: list[Path] = []
    if resolved.active_scope == "shared":
        roots.append(resolved.shared_root)
    elif resolved.project_root is not None:
        roots.append(resolved.project_root)
    return roots


def list_notes(
    resolved: Resolved,
    note_type: NoteType | None = None,
    tag: str | None = None,
    status: str | None = None,
) -> list[NoteSummary]:
    out: list[NoteSummary] = []
    for root in _scope_roots(resolved):
        for path in list_note_files(root, note_type=note_type, include_staging=True):
            try:
                nf = read_note_file(path)
            except Exception:
                continue
            md = nf.metadata
            tags = md.get("tags") or []
            if tag is not None and tag not in tags:
                continue
            if status is not None and md.get("status") != status:
                continue
            out.append(
                NoteSummary(
                    id=str(md.get("id", "")),
                    type=str(md.get("type", "")),
                    title=str(md.get("title", "")),
                    status=str(md.get("status", "")),
                    tags=list(tags),
                    project=str(md.get("project", "")),
                    path=path,
                )
            )
    out.sort(key=lambda s: s.id)
    return out


def show_note(resolved: Resolved, note_id: str) -> NoteFile:
    for root in _scope_roots(resolved):
        for path in list_note_files(root, include_staging=True):
            try:
                nf = read_note_file(path)
            except Exception:
                continue
            if nf.metadata.get("id") == note_id:
                return nf
    raise ShowError(f"note not found: {note_id}")
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/application/test_lister.py -v
```

Expected: all PASS.

- [ ] **Step 5: Write the failing CLI test**

`tests/cli/test_list_show_commands.py`:

```python
from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def _bootstrap(tmp_path: Path, monkeypatch) -> Path:
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["new", "concept", "JWT", "--scope", "shared", "--no-editor"])
    runner.invoke(app, ["new", "decision", "Use JWT", "--scope", "shared", "--no-editor"])
    return shared


def test_list_command_shows_both(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    result = runner.invoke(app, ["list", "--scope", "shared"])
    assert result.exit_code == 0, result.stdout
    assert "shared-concept-jwt" in result.stdout
    assert "shared-adr-0001" in result.stdout


def test_list_filter_by_type(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    result = runner.invoke(app, ["list", "--scope", "shared", "--type", "concept"])
    assert "shared-concept-jwt" in result.stdout
    assert "shared-adr-0001" not in result.stdout


def test_show_command_renders_body(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    result = runner.invoke(app, ["show", "shared-concept-jwt", "--scope", "shared"])
    assert result.exit_code == 0
    assert "shared-concept-jwt" in result.stdout
    assert "TODO" in result.stdout


def test_show_missing_returns_error(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    result = runner.invoke(app, ["show", "shared-concept-missing", "--scope", "shared"])
    assert result.exit_code != 0
```

- [ ] **Step 6: Append `list` and `show` commands to `src/vault/cli/main.py`**

```python
from rich.console import Console
from rich.table import Table

from vault.application.lister import ShowError, list_notes, show_note

_console = Console()


@app.command(name="list")
def list_cmd(
    type_: Annotated[str | None, typer.Option("--type", help="Filter by note type")] = None,
    status: Annotated[str | None, typer.Option("--status", help="Filter by status")] = None,
    tag: Annotated[str | None, typer.Option("--tag", help="Filter by tag")] = None,
    scope: Annotated[str | None, typer.Option("--scope", help="shared | project")] = None,
) -> None:
    """List notes in the active scope."""
    try:
        resolved = _load_resolved(scope)
    except ResolutionError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    note_type = NoteType(type_) if type_ else None
    summaries = list_notes(resolved, note_type=note_type, tag=tag, status=status)
    table = Table(title="Notes")
    for col in ("id", "type", "status", "title", "tags"):
        table.add_column(col)
    for s in summaries:
        table.add_row(s.id, s.type, s.status, s.title, ",".join(s.tags))
    _console.print(table)


@app.command()
def show(
    note_id: Annotated[str, typer.Argument(help="Note ID")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Show a single note by ID."""
    try:
        resolved = _load_resolved(scope)
        nf = show_note(resolved, note_id)
    except (ResolutionError, ShowError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    _console.print(nf.metadata)
    _console.print(nf.body)
```

- [ ] **Step 7: Run CLI test to verify it passes**

```bash
pytest tests/cli/test_list_show_commands.py -v
```

Expected: all PASS.

- [ ] **Step 8: Commit**

```bash
git add src/vault/application/lister.py tests/application/test_lister.py src/vault/cli/main.py tests/cli/test_list_show_commands.py
git commit -m "feat(cli): add 'vault list' and 'vault show' commands"
```

---

## Task 13: Validator + CLI `validate` Command

**Files:**
- Create: `src/vault/application/validator.py`
- Create: `tests/application/test_validator.py`
- Modify: `src/vault/cli/main.py` (add `validate`)
- Create: `tests/cli/test_validate_command.py`

- [ ] **Step 1: Write the failing application test**

`tests/application/test_validator.py`:

```python
from pathlib import Path

import pytest

from vault.application.resolver import Resolved
from vault.application.validator import (
    Severity,
    ValidationReport,
    validate_path,
    validate_vault,
)
from vault.infrastructure.filesystem import VaultLayout, write_note_file

VALID_FRONTMATTER = {
    "id": "shared-concept-jwt",
    "type": "concept",
    "title": "JWT",
    "status": "validated",
    "tags": [],
    "created_at": "2026-05-09",
    "updated_at": "2026-05-09",
    "project": "shared",
    "source": {"type": "manual", "evidence": []},
    "schema_version": "1.0",
    "related": [],
}


def test_validate_valid_note(tmp_path: Path):
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    p = shared / "concepts" / "jwt.md"
    write_note_file(p, VALID_FRONTMATTER, "## Definition\nA token.\n## Why it matters\nx\n## Examples\nx\n## Pitfalls\nx\n")
    report = validate_path(p)
    assert report.errors == []
    assert report.warnings == []


def test_validate_missing_field(tmp_path: Path):
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    bad = {k: v for k, v in VALID_FRONTMATTER.items() if k != "title"}
    p = shared / "concepts" / "jwt.md"
    write_note_file(p, bad, "body")
    report = validate_path(p)
    assert any("title" in m for _, m in report.errors)


def test_validate_unknown_field(tmp_path: Path):
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    bad = {**VALID_FRONTMATTER, "made_up": "x"}
    p = shared / "concepts" / "jwt.md"
    write_note_file(p, bad, "body")
    report = validate_path(p)
    assert any("made_up" in m or "extra" in m.lower() for _, m in report.errors)


def test_body_warning_for_missing_section(tmp_path: Path):
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    p = shared / "concepts" / "jwt.md"
    write_note_file(p, VALID_FRONTMATTER, "no headings here\n")
    report = validate_path(p)
    assert report.errors == []
    assert any(sev is Severity.WARNING for sev, _ in report.warnings)


def test_unresolved_related_warns(tmp_path: Path):
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    md = {**VALID_FRONTMATTER, "related": ["shared-concept-missing"]}
    p = shared / "concepts" / "jwt.md"
    write_note_file(p, md, "## Definition\nx\n")
    res = Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")
    report = validate_vault(res)
    assert any("shared-concept-missing" in m for _, m in report.warnings)


def test_validate_vault_aggregates_errors(tmp_path: Path):
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    write_note_file(shared / "concepts" / "ok.md", VALID_FRONTMATTER, "## Definition\nx\n## Why it matters\nx\n## Examples\nx\n## Pitfalls\nx\n")
    bad = {**VALID_FRONTMATTER, "id": "wrong-id-format"}
    write_note_file(shared / "concepts" / "bad.md", bad, "body")
    res = Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")
    report = validate_vault(res)
    assert report.errors  # bad.md should produce errors
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/application/test_validator.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement `src/vault/application/validator.py`**

```python
import re
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from pydantic import ValidationError

from vault.application.resolver import Resolved
from vault.domain.note import note_from_dict
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import list_note_files, read_note_file


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


@dataclass
class ValidationReport:
    errors: list[tuple[Path, str]] = field(default_factory=list)
    warnings: list[tuple[Severity, str]] = field(default_factory=list)


_RECOMMENDED_SECTIONS: dict[NoteType, tuple[str, ...]] = {
    NoteType.CONCEPT: ("Definition", "Why it matters", "Examples", "Pitfalls"),
    NoteType.DECISION: ("Context", "Decision", "Consequences"),
    NoteType.EDGE_CASE: ("Trigger", "Symptom", "Resolution"),
    NoteType.ANTI_PATTERN: ("What", "Why bad", "Use instead"),
    NoteType.REGULATION: ("Requirement", "Scope", "Compliance"),
    NoteType.PATTERN: ("Problem", "Solution", "When to use"),
}


def _h2_sections(body: str) -> set[str]:
    return {m.group(1).strip() for m in re.finditer(r"^##\s+(.+?)$", body, re.MULTILINE)}


def validate_path(path: Path) -> ValidationReport:
    report = ValidationReport()
    try:
        nf = read_note_file(path)
    except Exception as e:
        report.errors.append((path, f"read error: {e}"))
        return report

    try:
        note = note_from_dict(nf.metadata)
    except (ValidationError, ValueError) as e:
        report.errors.append((path, str(e)))
        return report

    expected = _RECOMMENDED_SECTIONS.get(note.type, ())
    found = _h2_sections(nf.body)
    missing = [s for s in expected if s not in found]
    if missing:
        report.warnings.append(
            (Severity.WARNING, f"{path}: missing recommended sections: {', '.join(missing)}")
        )
    return report


def validate_vault(resolved: Resolved) -> ValidationReport:
    report = ValidationReport()
    roots: list[Path] = []
    if resolved.active_scope == "shared":
        roots.append(resolved.shared_root)
    elif resolved.project_root is not None:
        roots.append(resolved.project_root)

    all_ids: set[str] = set()
    paths: list[Path] = []
    for root in roots:
        for p in list_note_files(root, include_staging=True):
            paths.append(p)
            sub = validate_path(p)
            report.errors.extend(sub.errors)
            report.warnings.extend(sub.warnings)
            try:
                nf = read_note_file(p)
                if isinstance(nf.metadata.get("id"), str):
                    all_ids.add(nf.metadata["id"])
            except Exception:
                pass

    for p in paths:
        try:
            nf = read_note_file(p)
        except Exception:
            continue
        for ref in nf.metadata.get("related") or []:
            if ref not in all_ids:
                report.warnings.append(
                    (Severity.WARNING, f"{p}: unresolved related id {ref!r}")
                )
    return report
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/application/test_validator.py -v
```

Expected: all PASS.

- [ ] **Step 5: Write the failing CLI test**

`tests/cli/test_validate_command.py`:

```python
from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app
from vault.infrastructure.filesystem import VaultLayout, write_note_file

runner = CliRunner()


def _setup(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    return shared


def test_validate_all_passes_for_clean_vault(tmp_path: Path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["validate", "--all", "--scope", "shared"])
    assert result.exit_code == 0


def test_validate_all_fails_when_invalid_note_present(tmp_path: Path, monkeypatch):
    shared = _setup(tmp_path, monkeypatch)
    bad = {
        "id": "shared-concept-jwt",
        "type": "concept",
        "title": "JWT",
        "status": "validated",
        "tags": [],
        "created_at": "2026-05-09",
        "updated_at": "2026-05-09",
        "project": "shared",
        "source": {"type": "manual", "evidence": []},
        "schema_version": "1.0",
        "related": [],
        "made_up": "x",  # rejected by extra=forbid
    }
    write_note_file(shared / "concepts" / "jwt.md", bad, "body")
    result = runner.invoke(app, ["validate", "--all", "--scope", "shared"])
    assert result.exit_code != 0
    assert "made_up" in result.stdout or "made_up" in (result.stderr or "")
```

- [ ] **Step 6: Append `validate` command to `src/vault/cli/main.py`**

```python
from vault.application.validator import validate_path, validate_vault


@app.command()
def validate(
    target: Annotated[Path | None, typer.Argument(help="Specific file to validate")] = None,
    all_: Annotated[bool, typer.Option("--all", help="Validate the entire active vault")] = False,
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Validate one note file or the entire active-scope vault."""
    if not (target or all_):
        typer.echo("Error: must pass a file path or --all", err=True)
        raise typer.Exit(code=2)
    if target and all_:
        typer.echo("Error: --all and a file path are mutually exclusive", err=True)
        raise typer.Exit(code=2)
    if target:
        report = validate_path(target)
    else:
        try:
            resolved = _load_resolved(scope)
        except ResolutionError as e:
            typer.echo(f"Error: {e}", err=True)
            raise typer.Exit(code=1) from e
        report = validate_vault(resolved)
    for path, msg in report.errors:
        typer.echo(f"ERROR {path}: {msg}")
    for sev, msg in report.warnings:
        typer.echo(f"{sev.value.upper()} {msg}")
    if report.errors:
        raise typer.Exit(code=1)
```

- [ ] **Step 7: Run CLI test to verify it passes**

```bash
pytest tests/cli/test_validate_command.py -v
```

Expected: all PASS.

- [ ] **Step 8: Commit**

```bash
git add src/vault/application/validator.py tests/application/test_validator.py src/vault/cli/main.py tests/cli/test_validate_command.py
git commit -m "feat(cli): add 'vault validate' with strict frontmatter + soft body checks"
```

---

## Task 14: Linker + CLI `link` and `unlink` Commands

**Files:**
- Create: `src/vault/application/linker.py`
- Create: `tests/application/test_linker.py`
- Modify: `src/vault/cli/main.py` (add `link`, `unlink`)
- Create: `tests/cli/test_link_unlink_commands.py`

- [ ] **Step 1: Write the failing application test**

`tests/application/test_linker.py`:

```python
from datetime import date
from pathlib import Path

import pytest

from vault.application.creator import create_note
from vault.application.linker import LinkError, link, unlink
from vault.application.lister import show_note
from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout


@pytest.fixture
def two_notes(tmp_path: Path) -> tuple[Resolved, str, str]:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    res = Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")
    a = create_note(res, NoteType.CONCEPT, "JWT", [], date(2026, 5, 9))
    b = create_note(res, NoteType.PATTERN, "Token Rotation", [], date(2026, 5, 9))
    return res, a, b


def test_link_adds_bidirectional(two_notes):
    res, a, b = two_notes
    link(res, a, b)
    na = show_note(res, a)
    nb = show_note(res, b)
    assert b in na.metadata["related"]
    assert a in nb.metadata["related"]


def test_link_idempotent(two_notes):
    res, a, b = two_notes
    link(res, a, b)
    link(res, a, b)
    na = show_note(res, a)
    assert na.metadata["related"].count(b) == 1


def test_unlink_removes_bidirectional(two_notes):
    res, a, b = two_notes
    link(res, a, b)
    unlink(res, a, b)
    na = show_note(res, a)
    nb = show_note(res, b)
    assert b not in na.metadata["related"]
    assert a not in nb.metadata["related"]


def test_link_self_rejected(two_notes):
    res, a, _ = two_notes
    with pytest.raises(LinkError, match="self"):
        link(res, a, a)


def test_link_unknown_id(two_notes):
    res, a, _ = two_notes
    with pytest.raises(LinkError, match="not found"):
        link(res, a, "shared-concept-missing")
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/application/test_linker.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement `src/vault/application/linker.py`**

```python
from pathlib import Path

from vault.application.lister import show_note
from vault.application.resolver import Resolved
from vault.infrastructure.filesystem import NoteFile, read_note_file
from vault.infrastructure.frontmatter import dump_note


class LinkError(Exception):
    pass


def _write_back(nf: NoteFile) -> None:
    nf.path.write_text(dump_note(nf.metadata, nf.body), encoding="utf-8")


def _mutate_related(nf: NoteFile, peer: str, *, add: bool) -> None:
    related = list(nf.metadata.get("related") or [])
    if add:
        if peer not in related:
            related.append(peer)
    else:
        related = [r for r in related if r != peer]
    nf.metadata["related"] = related
    _write_back(nf)


def _find(resolved: Resolved, note_id: str) -> NoteFile:
    try:
        return show_note(resolved, note_id)
    except Exception as e:
        raise LinkError(f"note not found: {note_id}") from e


def link(resolved: Resolved, a: str, b: str) -> None:
    if a == b:
        raise LinkError("cannot link a note to itself")
    note_a = _find(resolved, a)
    note_b = _find(resolved, b)
    _mutate_related(note_a, b, add=True)
    _mutate_related(note_b, a, add=True)


def unlink(resolved: Resolved, a: str, b: str) -> None:
    if a == b:
        raise LinkError("cannot unlink a note from itself")
    note_a = _find(resolved, a)
    note_b = _find(resolved, b)
    _mutate_related(note_a, b, add=False)
    _mutate_related(note_b, a, add=False)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/application/test_linker.py -v
```

Expected: all PASS.

- [ ] **Step 5: Write the failing CLI test**

`tests/cli/test_link_unlink_commands.py`:

```python
from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def _bootstrap(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["new", "concept", "JWT", "--scope", "shared", "--no-editor"])
    runner.invoke(app, ["new", "pattern", "Token Rotation", "--scope", "shared", "--no-editor"])


def test_link_command(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    result = runner.invoke(
        app,
        ["link", "shared-concept-jwt", "shared-pattern-token-rotation", "--scope", "shared"],
    )
    assert result.exit_code == 0
    show = runner.invoke(app, ["show", "shared-concept-jwt", "--scope", "shared"])
    assert "shared-pattern-token-rotation" in show.stdout


def test_unlink_command(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    runner.invoke(
        app,
        ["link", "shared-concept-jwt", "shared-pattern-token-rotation", "--scope", "shared"],
    )
    result = runner.invoke(
        app,
        ["unlink", "shared-concept-jwt", "shared-pattern-token-rotation", "--scope", "shared"],
    )
    assert result.exit_code == 0
    show = runner.invoke(app, ["show", "shared-concept-jwt", "--scope", "shared"])
    assert "shared-pattern-token-rotation" not in show.stdout
```

- [ ] **Step 6: Append `link` and `unlink` to `src/vault/cli/main.py`**

```python
from vault.application.linker import LinkError, link as _link, unlink as _unlink


@app.command()
def link(
    a: Annotated[str, typer.Argument(help="First note ID")],
    b: Annotated[str, typer.Argument(help="Second note ID")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Add a bidirectional related link between two notes."""
    try:
        resolved = _load_resolved(scope)
        _link(resolved, a, b)
    except (ResolutionError, LinkError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e


@app.command()
def unlink(
    a: Annotated[str, typer.Argument(help="First note ID")],
    b: Annotated[str, typer.Argument(help="Second note ID")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Remove a bidirectional related link between two notes."""
    try:
        resolved = _load_resolved(scope)
        _unlink(resolved, a, b)
    except (ResolutionError, LinkError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
```

- [ ] **Step 7: Run CLI test to verify it passes**

```bash
pytest tests/cli/test_link_unlink_commands.py -v
```

Expected: all PASS.

- [ ] **Step 8: Commit**

```bash
git add src/vault/application/linker.py tests/application/test_linker.py src/vault/cli/main.py tests/cli/test_link_unlink_commands.py
git commit -m "feat(cli): add 'vault link' and 'vault unlink' bidirectional"
```

---

## Task 15: Editor + CLI `edit` Command

**Files:**
- Create: `src/vault/application/editor.py`
- Create: `tests/application/test_editor.py`
- Modify: `src/vault/cli/main.py` (add `edit`, wire `new --no-editor` properly)
- Create: `tests/cli/test_edit_command.py`

- [ ] **Step 1: Write the failing application test**

`tests/application/test_editor.py`:

```python
from datetime import date
from pathlib import Path

import pytest

from vault.application.creator import create_note
from vault.application.editor import EditError, open_in_editor, resolve_note_path
from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout


@pytest.fixture
def populated(tmp_path: Path) -> Resolved:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    res = Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")
    create_note(res, NoteType.CONCEPT, "JWT", [], date(2026, 5, 9))
    return res


def test_resolve_note_path_finds_file(populated: Resolved):
    p = resolve_note_path(populated, "shared-concept-jwt")
    assert p.exists()


def test_resolve_note_path_unknown_raises(populated: Resolved):
    with pytest.raises(EditError, match="not found"):
        resolve_note_path(populated, "shared-concept-missing")


def test_open_in_editor_invokes_subprocess(populated: Resolved, monkeypatch):
    calls: list[list[str]] = []

    def fake_run(cmd, check):
        calls.append(cmd)

        class _R:
            returncode = 0

        return _R()

    monkeypatch.setattr("subprocess.run", fake_run)
    monkeypatch.setenv("EDITOR", "myedit")
    p = resolve_note_path(populated, "shared-concept-jwt")
    open_in_editor(p, editor_setting="$EDITOR")
    assert calls and calls[0][0] == "myedit"
    assert str(p) in calls[0]


def test_open_in_editor_explicit_setting(populated: Resolved, monkeypatch):
    seen: list[list[str]] = []
    monkeypatch.setattr("subprocess.run", lambda cmd, check: seen.append(cmd) or type("R", (), {"returncode": 0})())
    p = resolve_note_path(populated, "shared-concept-jwt")
    open_in_editor(p, editor_setting="vim")
    assert seen[0][0] == "vim"


def test_open_in_editor_unset_raises(populated: Resolved, monkeypatch):
    monkeypatch.delenv("EDITOR", raising=False)
    p = resolve_note_path(populated, "shared-concept-jwt")
    with pytest.raises(EditError, match="EDITOR"):
        open_in_editor(p, editor_setting="$EDITOR")
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/application/test_editor.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement `src/vault/application/editor.py`**

```python
import os
import subprocess
from pathlib import Path

from vault.application.lister import show_note
from vault.application.resolver import Resolved


class EditError(Exception):
    pass


def resolve_note_path(resolved: Resolved, note_id: str) -> Path:
    try:
        nf = show_note(resolved, note_id)
    except Exception as e:
        raise EditError(f"note not found: {note_id}") from e
    return nf.path


def open_in_editor(path: Path, editor_setting: str) -> None:
    editor = editor_setting
    if editor == "$EDITOR":
        editor = os.environ.get("EDITOR", "")
    if not editor:
        raise EditError("no editor configured: set $EDITOR or config 'editor' field")
    result = subprocess.run([editor, str(path)], check=False)
    if result.returncode != 0:
        raise EditError(f"editor exited with status {result.returncode}")
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/application/test_editor.py -v
```

Expected: all PASS.

- [ ] **Step 5: Write the failing CLI test**

`tests/cli/test_edit_command.py`:

```python
from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def _bootstrap(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["new", "concept", "JWT", "--scope", "shared", "--no-editor"])


def test_edit_no_editor_succeeds_without_running_editor(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    called: list[list[str]] = []
    monkeypatch.setattr(
        "subprocess.run", lambda cmd, check: called.append(cmd) or type("R", (), {"returncode": 0})()
    )
    result = runner.invoke(
        app, ["edit", "shared-concept-jwt", "--scope", "shared", "--no-editor"]
    )
    assert result.exit_code == 0
    assert called == []  # --no-editor must not invoke the editor


def test_edit_invokes_editor(tmp_path: Path, monkeypatch):
    _bootstrap(tmp_path, monkeypatch)
    called: list[list[str]] = []
    monkeypatch.setattr(
        "subprocess.run", lambda cmd, check: called.append(cmd) or type("R", (), {"returncode": 0})()
    )
    monkeypatch.setenv("EDITOR", "myedit")
    result = runner.invoke(app, ["edit", "shared-concept-jwt", "--scope", "shared"])
    assert result.exit_code == 0
    assert called and called[0][0] == "myedit"
```

- [ ] **Step 6: Append `edit` to `src/vault/cli/main.py` and wire `new --no-editor`**

Append:

```python
from vault.application.editor import EditError, open_in_editor, resolve_note_path


@app.command()
def edit(
    note_id: Annotated[str, typer.Argument(help="Note ID to edit")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
    no_editor: Annotated[bool, typer.Option("--no-editor", help="Skip $EDITOR (for agents)")] = False,
) -> None:
    """Open a note in $EDITOR (or skip with --no-editor)."""
    try:
        resolved = _load_resolved(scope)
        path = resolve_note_path(resolved, note_id)
    except (ResolutionError, EditError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    if no_editor:
        typer.echo(str(path))
        return
    cfg = load_global_config(_global_config_path())
    try:
        open_in_editor(path, editor_setting=cfg.editor)
    except EditError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
```

Now also wire `new`'s `--no-editor` to actually open the editor when the flag is absent. Replace the `if not no_editor: pass` in the `new` command with:

```python
    if not no_editor:
        cfg = load_global_config(_global_config_path())
        try:
            resolved2 = _load_resolved(scope)
            path = resolve_note_path(resolved2, nid)
            open_in_editor(path, editor_setting=cfg.editor)
        except EditError as e:
            typer.echo(f"warning: editor not invoked: {e}", err=True)
```

- [ ] **Step 7: Run CLI test to verify it passes**

```bash
pytest tests/cli/test_edit_command.py -v
```

Expected: all PASS.

- [ ] **Step 8: Commit**

```bash
git add src/vault/application/editor.py tests/application/test_editor.py src/vault/cli/main.py tests/cli/test_edit_command.py
git commit -m "feat(cli): add 'vault edit' and wire 'new' to open editor"
```

---

## Task 16: Promoter + CLI `promote` Command

**Files:**
- Create: `src/vault/application/promoter.py`
- Create: `tests/application/test_promoter.py`
- Modify: `src/vault/cli/main.py` (add `promote`)
- Create: `tests/cli/test_promote_command.py`

- [ ] **Step 1: Write the failing application test**

`tests/application/test_promoter.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/application/test_promoter.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implement `src/vault/application/promoter.py`**

```python
from pathlib import Path

from vault.application.resolver import Resolved
from vault.domain.note_type import FOLDER, NoteType
from vault.infrastructure.filesystem import VaultLayout, list_note_files, read_note_file


class PromoteError(Exception):
    pass


def _scope_root(resolved: Resolved) -> Path:
    if resolved.active_scope == "shared":
        return resolved.shared_root
    assert resolved.project_root is not None
    return resolved.project_root


def promote(resolved: Resolved, note_id: str) -> Path:
    root = _scope_root(resolved)
    staging = VaultLayout(root).staging()
    for path in staging.glob("*.md"):
        try:
            nf = read_note_file(path)
        except Exception:
            continue
        if nf.metadata.get("id") == note_id:
            note_type = NoteType(nf.metadata["type"])
            target_dir = root / FOLDER[note_type]
            target_dir.mkdir(exist_ok=True)
            target = target_dir / path.name
            if target.exists():
                raise PromoteError(f"target already exists: {target}")
            path.rename(target)
            return target
    # Not in staging — check if already promoted
    for path in list_note_files(root):
        try:
            nf = read_note_file(path)
        except Exception:
            continue
        if nf.metadata.get("id") == note_id:
            raise PromoteError(f"note {note_id} not in staging (already promoted)")
    raise PromoteError(f"note not found: {note_id}")
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/application/test_promoter.py -v
```

Expected: all PASS.

- [ ] **Step 5: Write the failing CLI test**

`tests/cli/test_promote_command.py`:

```python
from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def test_promote_command(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["new", "concept", "JWT", "--scope", "shared", "--no-editor"])
    result = runner.invoke(app, ["promote", "shared-concept-jwt", "--scope", "shared"])
    assert result.exit_code == 0
    assert (shared / "concepts").glob("*.md")
    staging_files = list((shared / "meta" / "staging").glob("*.md"))
    assert staging_files == []
```

- [ ] **Step 6: Append `promote` to `src/vault/cli/main.py`**

```python
from vault.application.promoter import PromoteError, promote as _promote


@app.command()
def promote(
    note_id: Annotated[str, typer.Argument(help="Note ID to promote out of staging")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Move a staged note to its typed folder in the active vault."""
    try:
        resolved = _load_resolved(scope)
        new_path = _promote(resolved, note_id)
    except (ResolutionError, PromoteError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(f"Promoted to {new_path}")
```

- [ ] **Step 7: Run CLI test to verify it passes**

```bash
pytest tests/cli/test_promote_command.py -v
```

Expected: all PASS.

- [ ] **Step 8: Commit**

```bash
git add src/vault/application/promoter.py tests/application/test_promoter.py src/vault/cli/main.py tests/cli/test_promote_command.py
git commit -m "feat(cli): add 'vault promote' staging→typed-folder primitive"
```

---

## Task 17: CLI `where` Command

**Files:**
- Modify: `src/vault/cli/main.py` (add `where`)
- Create: `tests/cli/test_where_command.py`

- [ ] **Step 1: Write the failing CLI test**

`tests/cli/test_where_command.py`:

```python
from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def test_where_prints_shared_path(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["where", "--scope", "shared"])
    assert result.exit_code == 0
    assert str(shared) in result.stdout


def test_where_prints_no_project_when_absent(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["where", "--scope", "shared"])
    assert "project: <none>" in result.stdout.lower() or "none" in result.stdout.lower()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/cli/test_where_command.py -v
```

Expected: `where` is not a known command.

- [ ] **Step 3: Append `where` to `src/vault/cli/main.py`**

```python
@app.command()
def where(
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Print resolved shared and project vault paths."""
    try:
        resolved = _load_resolved(scope)
    except ResolutionError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(f"shared: {resolved.shared_root}")
    typer.echo(f"project: {resolved.project_root if resolved.project_root else '<none>'}")
    typer.echo(f"project_name: {resolved.project_name or '<none>'}")
    typer.echo(f"active_scope: {resolved.active_scope}")
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/cli/test_where_command.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/vault/cli/main.py tests/cli/test_where_command.py
git commit -m "feat(cli): add 'vault where' for resolution debugging"
```

---

## Task 18: `--json` Flag for Structured Output

**Files:**
- Modify: `src/vault/cli/main.py` (add `--json` to `list`, `show`, `validate`, `where`)
- Create: `tests/cli/test_json_output.py`

- [ ] **Step 1: Write the failing test**

`tests/cli/test_json_output.py`:

```python
import json
from pathlib import Path

from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


def _setup(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["new", "concept", "JWT", "--scope", "shared", "--no-editor"])
    return shared


def test_list_json_emits_array(tmp_path: Path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["list", "--scope", "shared", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)
    assert data[0]["id"] == "shared-concept-jwt"


def test_show_json_emits_object(tmp_path: Path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["show", "shared-concept-jwt", "--scope", "shared", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["metadata"]["id"] == "shared-concept-jwt"
    assert "body" in data


def test_where_json(tmp_path: Path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    result = runner.invoke(app, ["where", "--scope", "shared", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "shared" in data
    assert "active_scope" in data
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/cli/test_json_output.py -v
```

Expected: `--json` not a known option on the relevant commands.

- [ ] **Step 3: Modify `src/vault/cli/main.py` — add `--json` to `list`, `show`, `where`**

For each command, add `json_: Annotated[bool, typer.Option("--json", help="JSON output")] = False` and branch the output. Replace the `list_cmd` body's table rendering with:

```python
    if json_:
        import json as _json
        payload = [
            {
                "id": s.id,
                "type": s.type,
                "status": s.status,
                "title": s.title,
                "tags": s.tags,
                "project": s.project,
                "path": str(s.path),
            }
            for s in summaries
        ]
        typer.echo(_json.dumps(payload))
        return
    table = Table(title="Notes")
    # ... rest unchanged
```

For `show`:

```python
    if json_:
        import json as _json
        typer.echo(_json.dumps({"metadata": _to_jsonable(nf.metadata), "body": nf.body}))
        return
    _console.print(nf.metadata)
    _console.print(nf.body)
```

For `where`:

```python
    if json_:
        import json as _json
        typer.echo(_json.dumps({
            "shared": str(resolved.shared_root),
            "project": str(resolved.project_root) if resolved.project_root else None,
            "project_name": resolved.project_name,
            "active_scope": resolved.active_scope,
        }))
        return
    typer.echo(f"shared: {resolved.shared_root}")
    # ... rest unchanged
```

Add a helper near the top of `main.py`:

```python
def _to_jsonable(obj):
    if isinstance(obj, dict):
        return {k: _to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_jsonable(x) for x in obj]
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    return obj
```

Add `json_` parameter to each command signature with the same Annotated declaration above.

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/cli/test_json_output.py -v
```

Expected: all PASS.

- [ ] **Step 5: Run the full test suite**

```bash
pytest --cov=vault --cov-branch --cov-report=term-missing
```

Expected: all tests pass, total coverage ≥80% line / ≥75% branch on `domain` and `application`. `creator.py` and `resolver.py` at 100% branch.

- [ ] **Step 6: Commit**

```bash
git add src/vault/cli/main.py tests/cli/test_json_output.py
git commit -m "feat(cli): add --json output flag to list, show, where"
```

---

## Task 19: Type-Specific Fixtures and Per-Type Validation Coverage

**Files:**
- Create: `tests/fixtures/example_vault/...` (a small reference vault)
- Create: `tests/fixtures/conftest.py`
- Create: `tests/test_fixture_vault.py`

- [ ] **Step 1: Create fixture vault structure**

```bash
mkdir -p tests/fixtures/example_vault/shared/{concepts,decisions,edge-cases,anti-patterns,regulations,patterns}
mkdir -p tests/fixtures/example_vault/shared/meta/staging
touch tests/fixtures/example_vault/shared/.vault-root
```

- [ ] **Step 2: Add one valid + one invalid note per type**

Use the `vault new` flow indirectly — for the test, write minimal hand-crafted notes. Create the following files (each with the content shown).

**Valid concept** — `tests/fixtures/example_vault/shared/concepts/jwt.md`:

```markdown
---
id: shared-concept-jwt
type: concept
title: JWT
status: validated
tags: [auth]
created_at: 2026-05-09
updated_at: 2026-05-09
project: shared
source:
  type: manual
  evidence: []
schema_version: "1.0"
related: []
---

## Definition
A token format.

## Why it matters
Stateless auth.

## Examples
Access tokens.

## Pitfalls
No revocation.
```

**Invalid concept** — `tests/fixtures/example_vault/shared/concepts/broken.md`:

```markdown
---
id: shared-concept-broken
type: concept
title: Broken
status: validated
tags: []
created_at: 2026-05-09
updated_at: 2026-05-09
project: shared
source:
  type: manual
  evidence: []
schema_version: "1.0"
related: []
made_up_field: boom
---

body
```

Repeat for the other five types: each gets one valid file with all recommended H2 sections and one invalid file with at least one schema violation (e.g., `decision` missing `supersedes` is fine — it's optional; instead violate by adding an unknown field, or by setting `id` with the wrong type prefix).

- [ ] **Step 3: Write the failing test**

`tests/test_fixture_vault.py`:

```python
from pathlib import Path

from vault.application.resolver import Resolved
from vault.application.validator import validate_path, validate_vault
from vault.infrastructure.filesystem import list_note_files

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "example_vault" / "shared"


def test_fixture_vault_valid_files_pass():
    for path in list_note_files(FIXTURE_ROOT):
        if path.stem == "broken" or "invalid" in path.stem:
            continue
        report = validate_path(path)
        assert report.errors == [], f"{path}: {report.errors}"


def test_fixture_vault_invalid_files_fail():
    bad_paths = [p for p in list_note_files(FIXTURE_ROOT) if "broken" in p.stem]
    assert bad_paths, "no invalid fixtures present"
    for p in bad_paths:
        report = validate_path(p)
        assert report.errors, f"expected errors for {p}, got none"


def test_full_vault_validate_runs():
    res = Resolved(
        shared_root=FIXTURE_ROOT, project_root=None, project_name=None, active_scope="shared"
    )
    report = validate_vault(res)
    # We expect errors (from the broken fixtures) but the function must complete
    assert isinstance(report.errors, list)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/test_fixture_vault.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/fixtures tests/test_fixture_vault.py
git commit -m "test: add reference vault fixtures with valid+invalid notes per type"
```

---

## Task 20: README + CI

**Files:**
- Create: `README.md`
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Write `README.md`**

```markdown
# vault-cli

Atomic-note knowledge vault for codified engineering knowledge. Hybrid topology (shared central vault + per-project `.vault/`), six note types (concept, decision/ADR, edge-case, anti-pattern, regulation, pattern), strict frontmatter validation, single staging area.

## Install

```bash
pipx install vault-cli
```

## Quickstart

```bash
# 1. Create the shared vault
vault init --shared --path ~/vault

# 2. Inside any project repo, create a project vault
cd ~/code/myrepo
vault init --project

# 3. Draft a new concept (lands in staging)
vault new concept "JWT" --tag auth

# 4. List drafts
vault list

# 5. Promote it out of staging
vault promote shared-concept-jwt

# 6. Validate the entire active vault
vault validate --all
```

## Commands

| Command | Purpose |
|---------|---------|
| `vault init --shared --path <dir>` | Create the central shared vault |
| `vault init --project [--name N]` | Create a project-local `.vault/` |
| `vault new <type> "<title>"` | Draft a new note in staging |
| `vault list [--type T] [--status S] [--tag X]` | List notes |
| `vault show <id>` | Render a single note |
| `vault validate [<path>\|--all]` | Schema + cross-ref check |
| `vault link <id-a> <id-b>` | Bidirectional related link |
| `vault unlink <id-a> <id-b>` | Remove a related link |
| `vault edit <id> [--no-editor]` | Open in `$EDITOR` |
| `vault promote <id>` | Move a staged note to its typed folder |
| `vault where` | Show resolved shared + project paths |

All commands accept `--scope shared|project` and (where applicable) `--json`.

## Spec

See [docs/superpowers/specs/2026-05-09-vault-foundation-design.md](docs/superpowers/specs/2026-05-09-vault-foundation-design.md).
```

- [ ] **Step 2: Write `.github/workflows/ci.yml`**

```yaml
name: ci

on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install
        run: |
          python -m pip install --upgrade pip
          pip install -e ".[dev]"
      - name: Lint
        run: |
          ruff check .
          ruff format --check .
      - name: Test
        run: pytest --cov=vault --cov-branch --cov-report=term --cov-fail-under=80
```

- [ ] **Step 3: Verify locally**

```bash
ruff check .
ruff format --check .
pytest --cov=vault --cov-branch --cov-fail-under=80
```

Expected: all green.

- [ ] **Step 4: Commit**

```bash
git add README.md .github/workflows/ci.yml
git commit -m "docs+ci: add README quickstart and GitHub Actions pipeline"
```

---

## Task 21: Final Acceptance — Definition of Done

- [ ] **Step 1: Verify `pipx install .` works end-to-end**

```bash
pipx install --force .
which vault
vault --help
```

Expected: `vault` command resolves and prints help with all 11 sub-commands listed.

- [ ] **Step 2: Walk through all 11 commands manually in a tmp dir**

```bash
TMP=$(mktemp -d)
cd "$TMP"
export VAULT_CONFIG_PATH="$TMP/config.toml"

vault init --shared --path "$TMP/vault"
mkdir myrepo && cd myrepo && vault init --project
vault where
vault new concept "JWT" --scope shared --no-editor
vault new pattern "Token Rotation" --scope shared --no-editor
vault new decision "Use JWT" --scope shared --no-editor
vault list --scope shared
vault show shared-concept-jwt --scope shared
vault link shared-concept-jwt shared-pattern-token-rotation --scope shared
vault validate --all --scope shared
vault unlink shared-concept-jwt shared-pattern-token-rotation --scope shared
vault promote shared-concept-jwt --scope shared
vault list --scope shared --json
```

Expected: every command exits 0 (validate may exit 1 if recommended sections missing — that's expected for skeleton notes; verify only schema errors are absent).

- [ ] **Step 3: Confirm coverage targets**

```bash
pytest --cov=vault --cov-branch --cov-report=term-missing
```

Expected:
- Total line coverage ≥ 80%, branch coverage ≥ 75% on `vault.domain` and `vault.application`.
- `vault.application.creator` and `vault.application.resolver` at 100% branch coverage.

- [ ] **Step 4: Tick the spec's Definition of Done**

Open `docs/superpowers/specs/2026-05-09-vault-foundation-design.md` §12. For each `[ ]`, verify the criterion holds and check it off in your head — do not edit the spec; the spec is the contract, not a tracker.

- [ ] **Step 5: Final commit and tag**

```bash
git tag -a v0.1.0 -m "Vault Foundation v0.1.0 — sub-project #1 complete"
```

---

## Self-Review Notes

Spec coverage check:
- §3 Tech Stack → Task 1
- §4 Filesystem Layout → Tasks 7, 10 (scaffold)
- §5 Note Schema → Tasks 2 (enums), 3 (NoteId), 4 (Source), 5 (notes)
- §6 Vault Resolution → Task 9
- §7 Configuration → Tasks 8, 10
- §8 CLI Surface (11 commands) → Tasks 10, 11, 12, 13, 14, 15, 16, 17 (+ §11 `--json` in Task 18)
- §9 Module Layout → enforced across all tasks
- §10 Error Handling → embedded in each command (typer.Exit codes, JSON support in Task 18)
- §11 Testing Strategy → tests in every task; Task 19 adds fixture vault; coverage gate in Task 20 CI
- §12 Definition of Done → Task 21
- §13 Open Questions → out of scope (correctly deferred)

No placeholders detected. Type/method names cross-reference consistently across tasks (`Resolved`, `VaultLayout`, `NoteId`, `note_from_dict`, `_load_resolved`, `_global_config_path`).
