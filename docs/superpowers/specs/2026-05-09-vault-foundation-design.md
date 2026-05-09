# Vault Foundation — Design

**Date:** 2026-05-09
**Status:** Approved (updated after dual-AI clash review 2026-05-09)
**Sub-project:** #1 of 6 (Vault Foundation)
**Parent system:** Knowledge Vault — atomic-note based codified-knowledge platform with reverse/forward agents, semantic search, and approval workflow.

## 1. Context

The parent system captures and curates engineering knowledge as atomic notes (concepts, decisions/ADRs, edge-cases, anti-patterns, regulations, patterns). Six sub-projects compose the system; this spec covers only the foundation.

Build order across sub-projects:

| # | Sub-project | Depends on |
|---|-------------|------------|
| **1** | **Vault Foundation** | — |
| 2 | Approval Workflow | 1 |
| 3 | Reverse Agent | 1, 2 |
| 4 | Search & Retrieval | 1 |
| 5 | Forward Agent | 1, 2 |
| 6 | Metrics & Web UI | All |

Foundation defines the data contract every later sub-project reads from and writes to. Getting the schema, layout, and resolution right here removes ambiguity downstream.

## 2. Scope

### In scope

- Physical vault topology (hybrid: shared central + project-local)
- Atomic note schema with strict frontmatter validation and soft body validation
- Six note types with type-specific pydantic models
- CLI for manual note creation, listing, viewing, validation, linking
- Hybrid vault resolution (cwd walk-up + config-driven shared path)
- Single staging directory per vault
- `vault promote` primitive for moving notes from staging into the vault tree

### Out of scope (deferred to later sub-projects)

- Interactive review/diff/accept-reject UX → Approval Workflow (#2)
- Duplicate detection, `memory.json` noise filter → #2
- Codebase scanning, git-history mining → Reverse Agent (#3)
- Embeddings, semantic search → Search (#4)
- Hooks, real-time capture → Forward Agent (#5)
- Web UI, metrics dashboard → #6

## 3. Tech Stack

- **Python 3.11+** (uv for dependency management, pipx for distribution)
- **pydantic v2** — note-type models, strict validation
- **typer** — CLI framework (type-hint based)
- **python-frontmatter** — YAML frontmatter parsing
- **rich** — terminal output for `list`, `show`, validation reports
- **tomllib** (stdlib) — config parsing
- **pytest + typer.testing.CliRunner** — tests
- **ruff** — lint and format

Rationale: Python aligns with the future Search sub-project's ML/embedding ecosystem (sqlite-vec, sentence-transformers) and with the Anthropic SDK that downstream agents will use.

## 4. Filesystem Layout

### Shared vault

Location resolved from `~/.config/vault/config.toml` (`shared_path` key).

```
~/vault/
├── shared/
│   ├── concepts/
│   ├── decisions/
│   ├── patterns/
│   ├── anti-patterns/
│   ├── edge-cases/
│   └── regulations/
├── projects/                  # fallback for projects without their own .vault/
│   └── <project-name>/
│       ├── concepts/
│       ├── decisions/
│       └── ...
├── meta/
│   └── staging/               # single staging area for shared-scope drafts
└── .vault-root                # marker file (presence = vault root)
```

### Project-local vault (optional, in-repo)

```
<repo>/.vault/
├── concepts/
├── decisions/
├── patterns/
├── anti-patterns/
├── edge-cases/
├── regulations/
├── meta/
│   └── staging/               # staging for project-scope drafts
├── config.toml                # project name + per-project overrides
└── .vault-root
```

A project may use either the in-repo `.vault/` or the fallback `~/vault/projects/<name>/`. The CLI prefers in-repo when both exist.

## 5. Note Schema

### Frontmatter — core required fields (BaseNote)

| Field | Type | Notes |
|-------|------|-------|
| `id` | `str` | `<scope>-<type>-<slug-or-number>`, unique within its scope |
| `type` | enum | `concept \| decision \| edge-case \| anti-pattern \| regulation \| pattern` |
| `title` | `str` | Human-readable, one line |
| `status` | enum | `draft \| proposed \| validated \| deprecated \| superseded` |
| `tags` | `list[str]` | Free-form, lowercase, hyphenated |
| `created_at` | `date` | ISO 8601 |
| `updated_at` | `date` | ISO 8601 |
| `project` | `str` | `shared` or `<project-name>` |
| `source` | object | `{ type: manual\|reverse-agent\|forward-agent, evidence: list[Evidence] }` where `Evidence = { url?: str, commit?: str, file_path?: str, note: str }` |
| `schema_version` | `str` | Semver string, currently `"1.0"`. Allows future sub-projects to add required fields with a migration path. |
| `related` | `list[str]` | Other note IDs (cross-references) |

### Type-specific models

Each type extends `BaseNote` with optional fields and a recommended body template (H2 sections). Body sections are validated with **warnings**, not errors.

| Type | Extra frontmatter fields | Recommended body sections |
|------|--------------------------|---------------------------|
| `concept` | — | Definition / Why it matters / Examples / Pitfalls |
| `decision` | `supersedes: list[str]`, `superseded_by: str \| null` | Context / Decision / Consequences |
| `edge-case` | `triggers: list[str]` | Trigger / Symptom / Resolution |
| `anti-pattern` | `alternative_id: str \| null` | What / Why bad / Use instead |
| `regulation` | `jurisdiction: str`, `effective_date: date` | Requirement / Scope / Compliance |
| `pattern` | — | Problem / Solution / When to use |

### ID scheme

`<scope>-<type-prefix>-<slug-or-number>` where:

- `scope` = `shared` or `<project-name>`
- `type-prefix` mapping (stable, never change):

  | NoteType | ID prefix | Folder |
  |----------|-----------|--------|
  | `concept` | `concept` | `concepts/` |
  | `decision` | `adr` | `decisions/` |
  | `edge-case` | `edge` | `edge-cases/` |
  | `anti-pattern` | `anti` | `anti-patterns/` |
  | `regulation` | `reg` | `regulations/` |
  | `pattern` | `pattern` | `patterns/` |

- `decision` notes use auto-incremented zero-padded 4-digit numbers (`synchro-adr-0007`). Next number = max numeric suffix found in the scope's `decisions/` folder + 1. Gaps are not reused. Counter is per-scope (shared and each project number independently).
- All other types use slugified titles (`shared-concept-jwt`). Slug = lowercase, ASCII, hyphen-separated, max 60 chars.
- **ID immutability:** IDs are frozen at creation time. Changing a note's `title` never changes its `id`. There is no `vault rename` command in v1; the ID is the stable identity, the title is display text.

**ID collision** = same `id` field already exists anywhere within the same scope (across all type folders + staging). `vault new` checks before writing and aborts on collision; never silently overwrites.

### Validation layers

1. **Frontmatter (strict):** pydantic models reject unknown fields, type mismatches, missing required fields.
2. **Body (soft):** missing recommended H2 sections produce warnings, not errors.
3. **Cross-references (soft):** unresolved `related[]` IDs produce warnings (forward references allowed during drafts).

## 6. Vault Resolution

When a CLI command runs, the system resolves "current project vault" using a `.vault-root` marker — analogous to git's `.git/`:

1. Walk upward from cwd looking for `.vault-root`. If found, that directory is the project vault root.
2. If not found, project scope is unavailable; only `shared` writes are permitted (or via `--project <name>` flag using the `~/vault/projects/<name>/` fallback).
3. The shared vault path is always read from `~/.config/vault/config.toml`.
4. The `--scope shared|project` flag on any write command overrides the auto-resolution.
5. `vault where` prints the resolved shared and project paths for debugging.

## 7. Configuration

### Global config — `~/.config/vault/config.toml`

```toml
shared_path = "~/vault"
editor = "$EDITOR"
default_scope = "project"     # falls back to "shared" if cwd has no project vault
```

### Project config — `<repo>/.vault/config.toml` (optional)

```toml
name = "synchro"              # project ID slug; defaults to repo dirname
```

## 8. CLI Surface (v1)

| Command | Behavior |
|---------|----------|
| `vault init --shared --path <dir>` | Creates shared vault skeleton, writes global config |
| `vault init --project [--name <n>]` | Creates `.vault/` in cwd |
| `vault new <type> "<title>" [--scope] [--tags] [--project]` | Creates a new note in the appropriate `meta/staging/`, opens editor |
| `vault list [--type] [--status] [--scope] [--tag] [--project]` | Filtered listing with rich-rendered table |
| `vault show <id>` | Renders a single note (frontmatter + body) |
| `vault validate [<path> \| --all]` | Runs schema + cross-ref validation, exits non-zero on errors |
| `vault link <id-a> <id-b>` | Adds bidirectional `related[]` entries |
| `vault unlink <id-a> <id-b>` | Removes bidirectional `related[]` entries |
| `vault edit <id> [--no-editor]` | Opens note in `$EDITOR`; `--no-editor` skips editor (for agent/automated use) |
| `vault promote <id>` | Moves a note from `meta/staging/` to its proper `<type>/` folder (Approval Workflow #2 will wrap this) |
| `vault where` | Prints resolved shared + project vault paths |

All commands accept `--json` for machine-readable output (used by future agent integrations).

## 9. Module Layout (DDD)

```
src/vault/
├── domain/
│   ├── note.py               # BaseNote + 6 type-specific models
│   ├── note_id.py            # ID parsing + generation
│   ├── note_type.py          # NoteType enum
│   └── status.py             # Status enum
├── infrastructure/
│   ├── filesystem.py         # Vault tree walking, read/write notes
│   ├── frontmatter.py        # YAML parse/serialize wrapper
│   └── config.py             # TOML config loader
├── application/
│   ├── resolver.py           # Hybrid vault resolution
│   ├── creator.py            # `vault new`
│   ├── validator.py          # `vault validate`
│   ├── lister.py             # `vault list`, `vault show`
│   ├── linker.py             # `vault link`
│   └── promoter.py           # `vault promote`
└── cli/
    └── main.py               # typer entrypoint, command bindings

tests/
├── domain/
├── infrastructure/
├── application/
├── cli/
└── fixtures/
    └── example_vault/        # at least one valid + one invalid note per type
```

Each module targets <300 lines. Domain layer has zero IO. Infrastructure handles filesystem and parsing. Application orchestrates business rules. CLI binds typer commands to application functions.

## 10. Error Handling

- **Validation failures:** human-readable default output with file path, field, and reason; `--json` flag emits structured errors for tooling.
- **ID collision on `vault new`:** abort with a clear message; never silently overwrite.
- **Missing config or shared vault:** clear instructions on running `vault init --shared`.
- **Filesystem errors:** propagate with the offending path and the underlying cause.
- No command exits 0 on partial failure. Either it succeeds or it explains what broke.

## 11. Testing Strategy

- **Domain:** pydantic model unit tests for required/optional fields, invalid values, enum coverage.
- **Infrastructure:** `tmp_path` fixtures for filesystem read/write; round-trip frontmatter parsing.
- **Application:** in-memory fixture vaults exercising resolver, creator, validator, lister, linker, promoter.
- **CLI:** `typer.testing.CliRunner` for end-to-end command tests.
- **Coverage targets:** 80%+ line, 75%+ branch on `domain` and `application` packages. `creator.py` and `resolver.py` must reach 100% branch coverage given their role as the data-contract enforcement points.
- **Fixtures:** at least one valid and one invalid note per type, plus a small mixed shared+project vault.

## 12. Definition of Done

- [ ] `pipx install .` produces a working `vault` command
- [ ] All eleven v1 CLI commands work end-to-end
- [ ] Six note types each have a pydantic model + at least one valid + one invalid fixture
- [ ] `vault init --shared` and `vault init --project` both bootstrap correctly
- [ ] `vault validate --all` traverses shared, project, and staging trees
- [ ] CI runs `pytest` (green), `ruff check` (clean), `ruff format --check` (clean)
- [ ] README documents installation and a 5-minute quickstart

## 13. Open Questions for Later Sub-projects

These are intentionally unresolved here and will surface in the relevant sub-project's spec:

- **#2 Approval Workflow:** What does the interactive review UX look like? Per-note diff or batch?
- **#3 Reverse Agent:** What heuristics drive code-to-note extraction? Token budget per scan?
- **#4 Search:** Embedding model choice, sqlite-vec schema, hybrid keyword + vector ranking?
- **#5 Forward Agent:** Hook-based vs. command-based capture trigger?
- **#6 Metrics:** What manual-baseline durations per note type are credible?
