# Approval Workflow — Design

**Date:** 2026-05-10
**Status:** Approved (updated after dual-AI clash review 2026-05-10)
**Sub-project:** #2 of 6 (Approval Workflow)
**Parent system:** Knowledge Vault

## 1. Context

Vault Foundation (#1) provides a structured store of engineering knowledge with a lifecycle: `draft → proposed → validated → deprecated/superseded`. However, no commands existed to drive notes through that lifecycle after the initial `vault promote`. This sub-project adds the review layer — the commands and logic that transition notes between statuses and enforce valid state machines.

Build order context:

| # | Sub-project | Status |
|---|-------------|--------|
| 1 | Vault Foundation | Done |
| 4 | Semantic Search | Done |
| **2** | **Approval Workflow** | This spec |
| 3, 5, 6 | Remaining sub-projects | Later |

## 2. Scope

### In scope

- `vault propose <id>` — submits a draft for review (`draft → proposed`)
- `vault review <id>` — interactive terminal review: shows note summary, prompts for accept / reject / skip
- `vault approve <id>` — non-interactive shortcut: `proposed → validated` + auto-promote
- `vault reject <id> [--reason "..."]` — non-interactive shortcut: `proposed → draft`
- `vault deprecate <id> [--reason "..."]` — marks a validated note as deprecated (`validated → deprecated`)
- Reason text written to a `## Review Notes` body section when provided

### Out of scope

- `superseded` transition (already handled implicitly via `vault link` + `superseded_by` field; deferred to #3)
- Email / Slack notifications
- Multi-reviewer queues or approval counts
- Audit log of who approved what (no auth layer in this system)

## 3. Lifecycle Transitions

```
draft ──vault propose──→ proposed ──vault approve──→ validated ──vault deprecate──→ deprecated
                         proposed ──vault reject───→ draft
```

Only valid transitions are permitted. Any command applied to a note in an incompatible status raises `ApprovalError` and exits non-zero.

| Command | Required current status | New status | Auto-promote? |
|---------|------------------------|------------|---------------|
| `propose` | `draft` | `proposed` | No |
| `approve` | `proposed` | `validated` | Yes |
| `reject` | `proposed` | `draft` | No |
| `deprecate` | `validated` | `deprecated` | No |

**Terminal state:** `deprecated` is intentionally terminal — there is no exit transition. A deprecated note stays deprecated; it can be referenced but not re-proposed.

**Unrecognised status inputs** (e.g., a note with `status: superseded` passed to `vault approve`) raise `ApprovalError("cannot approve: status is 'superseded'")` and exit 1.

## 4. CLI Commands

### `vault propose <id>`

```bash
vault propose shared-concept-idempotency
vault propose myrepo-adr-0003 --scope project
```

- Locates note by ID across the active scope
- Validates current status is `draft`; raises `ApprovalError` otherwise
- Updates `status: proposed` and `updated_at: <today>` in frontmatter
- Note remains in staging — promote is not triggered

### `vault review <id>`

```bash
vault review shared-concept-idempotency
```

Displays a summary panel using `rich`:

```
─────────────────────────────────────────────────
id:     shared-concept-idempotency
type:   concept  │  status: proposed
tags:   api, reliability
scope:  shared

Idempotency

An operation is idempotent if calling it multiple times...
─────────────────────────────────────────────────
[a] accept   [r] reject   [s] skip  › _
```

Behaviour per keypress:

| Key | Action |
|-----|--------|
| `a` | `proposed → validated` + auto-promote (calls `approve`) |
| `r` | Prompts for optional reason, then `proposed → draft` (calls `reject`) |
| `s` | No-op, exits 0 |

- Only notes with `status: proposed` are reviewable; others print an error and exit 1
- `vault review` requires an interactive terminal. Piped or non-interactive invocations (e.g., from an automated agent) will fail at the keypress read — agents must use `vault approve` or `vault reject` directly
- `vault review` is not tested end-to-end in CI — `reviewer.py` is isolated so its approver calls are unit-tested separately
- Single-keypress input is implemented with `tty.setraw(sys.stdin.fileno())` + `sys.stdin.read(1)` + `termios.tcsetattr` restore in a `finally` block (stdlib-only; no new dependency)

### `vault approve <id>`

```bash
vault approve shared-concept-idempotency
```

Equivalent to choosing `a` in `vault review`. Intended for scripts and agents. No reason field — approval needs no justification.

### `vault reject <id> [--reason "..."]`

```bash
vault reject shared-concept-idempotency --reason "Definition section eksik"
```

Sets `status: draft`, updates `updated_at`. If `--reason` is provided, appends or replaces a `## Review Notes` section in the note body.

### `vault deprecate <id> [--reason "..."]`

```bash
vault deprecate shared-concept-idempotency --reason "Artık kullanılmıyor"
```

Sets `status: deprecated`, updates `updated_at`. Reason written to body if provided. Note is **not** moved — it stays in its current location.

## 5. Reason Storage

When `--reason` is provided (for `reject` or `deprecate`), the text is written into the note body as a `## Review Notes` section:

```markdown
## Review Notes

Definition section eksik
```

**Section boundary rule:** The `## Review Notes` section extends from its heading line to the next heading of level 2 or higher (`##`+), or to end of file if no such heading follows. Content after the section (e.g., a `## References` section) is preserved.

**Code block exclusion:** Heading detection is performed only outside fenced code blocks. Lines inside ` ``` ` fences are not matched as section headers.

If a `## Review Notes` section already exists (under the rules above), it is replaced. The section is appended at the end of the body if it does not exist.

**Note:** `vault approve` does not accept `--reason`. Approval needs no justification. This is intentional.

## 6. Module Layout

New files added to the existing structure:

```
src/vault/
└── application/
    ├── approver.py       ← business logic: propose, approve, reject, deprecate
    └── reviewer.py       ← interactive review flow using rich

tests/
├── application/
│   ├── test_approver.py
│   └── test_reviewer.py
└── cli/
    └── test_approval_commands.py
```

`cli/main.py` is extended with five new commands: `propose`, `review`, `approve`, `reject`, `deprecate`.

## 7. `approver.py` Interface

```python
class ApprovalError(Exception):
    pass

def propose(resolved: Resolved, note_id: str) -> Path: ...
def approve(resolved: Resolved, note_id: str) -> Path: ...
def reject(resolved: Resolved, note_id: str, reason: str | None = None) -> Path: ...
def deprecate(resolved: Resolved, note_id: str, reason: str | None = None) -> Path: ...
```

All functions:
- Return the path of the updated note
- Raise `ApprovalError` on invalid status transition or note not found
- Read/write frontmatter via existing `infrastructure/frontmatter.py` and `infrastructure/filesystem.py`
- Call the existing `promoter.promote()` for auto-promote in `approve`

**`approve` precondition check:** Before writing any frontmatter, `approve` calls `promoter.check_promote_preconditions(note_path)` (or equivalent) to verify the target typed-folder path does not already exist. If the precondition fails, `PromoteError` is raised before any mutation — no split-state can occur.

## 8. `reviewer.py` Interface

```python
def review(resolved: Resolved, note_id: str) -> None: ...
```

- Builds a summary from `NoteFile` metadata + first 300 chars of body
- Renders panel with `rich`
- Reads a single keypress (no Enter required): `a`, `r`, `s` — implemented via `tty.setraw` + `sys.stdin.read(1)` in a `try/finally` that restores terminal state with `termios.tcsetattr`
- On `r`: prompts for optional reason with `rich.prompt.Prompt.ask`
- Delegates to `approver.approve` / `approver.reject` accordingly
- The prompt logic is extracted into a replaceable parameter for testing:
  `def review(resolved, note_id, *, _prompt_fn=_default_prompt) -> None`

## 9. Frontmatter Update Pattern

Both `approver.py` functions follow the same pattern used by `linker.py`:

1. `read_note_file(path)` → get raw text + parsed metadata
2. Mutate the relevant fields in the metadata dict
3. If a reason is provided (`reject`, `deprecate`): apply the `## Review Notes` body mutation per §5 rules before serialization
4. Re-serialize frontmatter with `dump_frontmatter(metadata)` + updated body
5. Write atomically: write serialized content to a temp file in the same directory, then `os.replace(tmp, path)`

`updated_at` is always set to `date.today()` on any status change.

**Cross-reference:** Step 3 is defined by the boundary and replacement rules in §5. §9 and §5 together define the complete write operation.

## 10. Testing Strategy

### `test_approver.py`

Uses a fixture vault with notes at various statuses. No mocking — pure filesystem operations.

| Test | Assertion |
|------|-----------|
| `propose`: draft → proposed | frontmatter status updated |
| `propose` on non-draft | `ApprovalError` raised |
| `approve`: proposed → validated + promoted | status updated, file moved to typed folder |
| `approve` on non-proposed | `ApprovalError` raised |
| `approve` with PromoteError precondition (target exists) | `PromoteError` raised before any frontmatter write |
| `reject`: proposed → draft | status updated, file stays in staging |
| `reject` with reason | `## Review Notes` section present in body |
| `reject` replaces existing Review Notes with trailing section | old section replaced, trailing section preserved |
| `deprecate`: validated → deprecated | status updated |
| `deprecate` with reason | `## Review Notes` section present in body |
| `deprecate` on non-validated | `ApprovalError` raised |

### `test_reviewer.py`

Uses `_prompt_fn` injection. No real terminal or keypress required.

| Test | Assertion |
|------|-----------|
| accept path (`_prompt_fn` returns `'a'`) | `approve` called, status validated |
| reject-with-reason path (`_prompt_fn` returns `('r', 'some reason')`) | `reject` called, Review Notes present |
| skip path (`_prompt_fn` returns `'s'`) | no approver call, exits 0 |

### `test_approval_commands.py`

Uses `CliRunner` + fixture vault + `VAULT_CONFIG_PATH` env override.

| Test | Assertion |
|------|-----------|
| `vault propose <id>` | exit 0, status updated |
| `vault propose <id>` wrong status | exit 1 |
| `vault approve <id>` | exit 0, file moved |
| `vault reject <id> --reason "..."` | exit 0, Review Notes present |
| `vault deprecate <id> --reason "..."` | exit 0, Review Notes present |
| `vault deprecate <id>` | exit 0, status deprecated |
| `vault review` | `reviewer.review` mocked, not invoked directly |

## 11. Error Handling

| Situation | Behaviour |
|-----------|-----------|
| Note not found | `ApprovalError("note not found: <id>")`, exit 1 |
| Wrong current status | `ApprovalError("cannot propose: status is 'validated'")`, exit 1 |
| Promote precondition fails (target exists) | `PromoteError` raised before any frontmatter mutation, exit 1 |
| Promote fails after precondition passes | `PromoteError` propagated, exit 1 (rare; target appeared between check and move) |
| Frontmatter parse error | `FrontmatterParseError` propagated, exit 1 |

## 12. Definition of Done

- [ ] `vault propose` transitions `draft → proposed`
- [ ] `vault approve` transitions `proposed → validated` and promotes the note
- [ ] `vault approve` checks promote preconditions before writing any frontmatter
- [ ] `vault reject` transitions `proposed → draft`, writes reason to body
- [ ] `vault deprecate` transitions `validated → deprecated`
- [ ] `vault review` renders summary and delegates to approver functions
- [ ] `vault review` restores terminal state on exception via `try/finally`
- [ ] Invalid status transitions exit non-zero with a clear message
- [ ] All tests pass in CI; no model download, no external dependencies added
