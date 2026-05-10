# Approval Workflow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `vault propose/review/approve/reject/deprecate` commands that drive notes through the `draft → proposed → validated → deprecated` lifecycle.

**Architecture:** Business logic lives in `approver.py` (pure functions, filesystem-only) and `reviewer.py` (interactive terminal flow delegating to `approver.py`). `promoter.py` gets a new `check_promote_preconditions` helper so `approve` can verify the target path is clear *before* mutating frontmatter. Five commands are wired into `cli/main.py` following the existing pattern.

**Tech Stack:** Python 3.11+, typer, rich (already a dependency), stdlib `tty`/`termios` for single-keypress input (no new dependencies).

---

## File Map

| File | Action | Responsibility |
|------|--------|----------------|
| `src/vault/application/promoter.py` | Modify | Add `check_promote_preconditions(resolved, note_id)` |
| `src/vault/application/approver.py` | Create | `propose`, `approve`, `reject`, `deprecate`, `ApprovalError`, `_set_review_notes`, `_atomic_write` |
| `src/vault/application/reviewer.py` | Create | Interactive `review` flow; delegates to `approver.py` |
| `src/vault/cli/main.py` | Modify | Five new commands |
| `tests/application/test_promoter.py` | Modify | Three new tests for `check_promote_preconditions` |
| `tests/application/test_approver.py` | Create | 11 unit tests |
| `tests/application/test_reviewer.py` | Create | 3 unit tests (no real terminal) |
| `tests/cli/test_approval_commands.py` | Create | 7 CLI integration tests |

---

## Task 1: Extend `promoter.py` with `check_promote_preconditions`

**Files:**
- Modify: `src/vault/application/promoter.py`
- Modify: `tests/application/test_promoter.py`

- [ ] **Step 1: Write three failing tests**

Add to the bottom of `tests/application/test_promoter.py` (keep existing imports and fixtures intact):

```python
from vault.application.promoter import check_promote_preconditions


def test_check_promote_preconditions_passes(staged):
    res, nid = staged
    check_promote_preconditions(res, nid)  # must not raise


def test_check_promote_preconditions_raises_when_target_exists(staged):
    res, nid = staged
    layout = VaultLayout(res.shared_root)
    staging_file = next(layout.staging().glob("*.md"))
    target_dir = res.shared_root / "concepts"
    target_dir.mkdir(exist_ok=True)
    (target_dir / staging_file.name).touch()
    with pytest.raises(PromoteError, match="target already exists"):
        check_promote_preconditions(res, nid)


def test_check_promote_preconditions_raises_when_not_in_staging(staged):
    res, nid = staged
    promote(res, nid)  # move out of staging first
    with pytest.raises(PromoteError, match="not found in staging"):
        check_promote_preconditions(res, nid)
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/application/test_promoter.py::test_check_promote_preconditions_passes \
       tests/application/test_promoter.py::test_check_promote_preconditions_raises_when_target_exists \
       tests/application/test_promoter.py::test_check_promote_preconditions_raises_when_not_in_staging -v
```
Expected: FAIL with `ImportError: cannot import name 'check_promote_preconditions'`

- [ ] **Step 3: Add `check_promote_preconditions` to `promoter.py`**

Append after the existing `promote` function in `src/vault/application/promoter.py`:

```python
def check_promote_preconditions(resolved: Resolved, note_id: str) -> None:
    """Raises PromoteError if the note cannot be promoted to its typed folder."""
    root = _scope_root(resolved)
    staging = VaultLayout(root).staging()
    for path in staging.glob("*.md"):
        try:
            nf = read_note_file(path)
        except (OSError, FrontmatterParseError):
            continue
        if nf.metadata.get("id") == note_id:
            note_type = NoteType(nf.metadata["type"])
            target_dir = root / FOLDER[note_type]
            target = target_dir / path.name
            if target.exists():
                raise PromoteError(f"target already exists: {target}")
            return
    raise PromoteError(f"note not found in staging: {note_id}")
```

- [ ] **Step 4: Run all promoter tests**

```
pytest tests/application/test_promoter.py -v
```
Expected: All 6 tests PASS (3 existing + 3 new)

- [ ] **Step 5: Commit**

```bash
git add src/vault/application/promoter.py tests/application/test_promoter.py
git commit -m "feat(promoter): add check_promote_preconditions helper"
```

---

## Task 2: Create `approver.py` — core business logic

**Files:**
- Create: `src/vault/application/approver.py`
- Create: `tests/application/test_approver.py`

- [ ] **Step 1: Write failing tests**

Create `tests/application/test_approver.py`:

```python
from datetime import date
from pathlib import Path

import pytest

from vault.application.approver import ApprovalError, approve, deprecate, propose, reject
from vault.application.creator import create_note
from vault.application.promoter import PromoteError
from vault.application.resolver import Resolved
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout, read_note_file
from vault.infrastructure.frontmatter import dump_note


@pytest.fixture
def resolved_shared(tmp_path: Path) -> Resolved:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    return Resolved(
        shared_root=shared, project_root=None, project_name=None, active_scope="shared"
    )


@pytest.fixture
def draft_note(resolved_shared: Resolved) -> tuple[Resolved, str]:
    nid = create_note(resolved_shared, NoteType.CONCEPT, "Test", [], date(2026, 5, 10))
    return resolved_shared, nid


@pytest.fixture
def proposed_note(draft_note: tuple[Resolved, str]) -> tuple[Resolved, str]:
    resolved, nid = draft_note
    propose(resolved, nid)
    return resolved, nid


@pytest.fixture
def validated_note(proposed_note: tuple[Resolved, str]) -> tuple[Resolved, str]:
    resolved, nid = proposed_note
    approve(resolved, nid)
    return resolved, nid


# ── propose ───────────────────────────────────────────────────────────────────

def test_propose_draft_to_proposed(draft_note):
    resolved, nid = draft_note
    path = propose(resolved, nid)
    nf = read_note_file(path)
    assert nf.metadata["status"] == "proposed"
    assert nf.metadata["updated_at"] == date.today()


def test_propose_non_draft_raises(proposed_note):
    resolved, nid = proposed_note
    with pytest.raises(ApprovalError, match="cannot propose"):
        propose(resolved, nid)


# ── approve ───────────────────────────────────────────────────────────────────

def test_approve_proposed_to_validated_and_promoted(proposed_note):
    resolved, nid = proposed_note
    path = approve(resolved, nid)
    nf = read_note_file(path)
    assert nf.metadata["status"] == "validated"
    assert path.parent.name == "concepts"


def test_approve_non_proposed_raises(draft_note):
    resolved, nid = draft_note
    with pytest.raises(ApprovalError, match="cannot approve"):
        approve(resolved, nid)


def test_approve_raises_promote_error_before_frontmatter_write_when_target_exists(proposed_note):
    resolved, nid = proposed_note
    staging_files = list(VaultLayout(resolved.shared_root).staging().glob("*.md"))
    target = resolved.shared_root / "concepts" / staging_files[0].name
    target.parent.mkdir(exist_ok=True)
    target.touch()
    with pytest.raises(PromoteError):
        approve(resolved, nid)
    # frontmatter must NOT have been mutated — status still "proposed"
    nf = read_note_file(staging_files[0])
    assert nf.metadata["status"] == "proposed"


# ── reject ────────────────────────────────────────────────────────────────────

def test_reject_proposed_to_draft(proposed_note):
    resolved, nid = proposed_note
    path = reject(resolved, nid)
    nf = read_note_file(path)
    assert nf.metadata["status"] == "draft"
    assert path.parent.name == "staging"


def test_reject_with_reason_adds_review_notes(proposed_note):
    resolved, nid = proposed_note
    path = reject(resolved, nid, reason="Definition section eksik")
    nf = read_note_file(path)
    assert "## Review Notes" in nf.body
    assert "Definition section eksik" in nf.body


def test_reject_replaces_existing_review_notes_and_preserves_trailing_section(proposed_note):
    resolved, nid = proposed_note
    staging = VaultLayout(resolved.shared_root).staging()
    path = next(staging.glob("*.md"))
    nf = read_note_file(path)
    # Inject an existing Review Notes section with content after it
    body = nf.body.rstrip("\n") + "\n\n## Review Notes\n\nOld reason\n\n## References\n\nSome refs\n"
    path.write_text(dump_note(nf.metadata, body), encoding="utf-8")
    reject(resolved, nid, reason="New reason")
    nf2 = read_note_file(path)
    assert "New reason" in nf2.body
    assert "Old reason" not in nf2.body
    assert "## References" in nf2.body


def test_reject_non_proposed_raises(draft_note):
    resolved, nid = draft_note
    with pytest.raises(ApprovalError, match="cannot reject"):
        reject(resolved, nid)


# ── deprecate ─────────────────────────────────────────────────────────────────

def test_deprecate_validated_to_deprecated(validated_note):
    resolved, nid = validated_note
    path = deprecate(resolved, nid)
    nf = read_note_file(path)
    assert nf.metadata["status"] == "deprecated"


def test_deprecate_with_reason_adds_review_notes(validated_note):
    resolved, nid = validated_note
    path = deprecate(resolved, nid, reason="No longer used")
    nf = read_note_file(path)
    assert "## Review Notes" in nf.body
    assert "No longer used" in nf.body


def test_deprecate_non_validated_raises(draft_note):
    resolved, nid = draft_note
    with pytest.raises(ApprovalError, match="cannot deprecate"):
        deprecate(resolved, nid)
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/application/test_approver.py -v
```
Expected: FAIL with `ModuleNotFoundError: No module named 'vault.application.approver'`

- [ ] **Step 3: Create `approver.py`**

Create `src/vault/application/approver.py`:

```python
import os
import re
from datetime import date
from pathlib import Path

from vault.application.lister import ShowError, show_note
from vault.application.promoter import check_promote_preconditions, promote
from vault.application.resolver import Resolved
from vault.infrastructure.frontmatter import dump_note


class ApprovalError(Exception):
    pass


def _find_note(resolved: Resolved, note_id: str):
    try:
        return show_note(resolved, note_id)
    except ShowError as e:
        raise ApprovalError(f"note not found: {note_id}") from e


def _set_review_notes(body: str, reason: str) -> str:
    """Append or replace the ## Review Notes section in the note body."""
    new_section = f"## Review Notes\n\n{reason.strip()}\n"
    lines = body.split("\n")
    in_fence = False
    start_idx: int | None = None
    end_idx: int | None = None
    for i, line in enumerate(lines):
        if line.startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            if line == "## Review Notes":
                start_idx = i
            elif start_idx is not None and re.match(r"^#{1,6} ", line):
                end_idx = i
                break
    if start_idx is not None:
        tail = lines[end_idx:] if end_idx is not None else []
        return "\n".join(lines[:start_idx] + new_section.split("\n") + tail)
    return body.rstrip("\n") + "\n\n" + new_section


def _atomic_write(path: Path, content: str) -> None:
    tmp = path.parent / (path.name + ".tmp")
    try:
        tmp.write_text(content, encoding="utf-8")
        os.replace(str(tmp), str(path))
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def propose(resolved: Resolved, note_id: str) -> Path:
    nf = _find_note(resolved, note_id)
    current = str(nf.metadata.get("status", ""))
    if current != "draft":
        raise ApprovalError(f"cannot propose: status is {current!r}")
    nf.metadata["status"] = "proposed"
    nf.metadata["updated_at"] = date.today()
    _atomic_write(nf.path, dump_note(nf.metadata, nf.body))
    return nf.path


def approve(resolved: Resolved, note_id: str) -> Path:
    nf = _find_note(resolved, note_id)
    current = str(nf.metadata.get("status", ""))
    if current != "proposed":
        raise ApprovalError(f"cannot approve: status is {current!r}")
    check_promote_preconditions(resolved, note_id)
    nf.metadata["status"] = "validated"
    nf.metadata["updated_at"] = date.today()
    _atomic_write(nf.path, dump_note(nf.metadata, nf.body))
    return promote(resolved, note_id)


def reject(resolved: Resolved, note_id: str, reason: str | None = None) -> Path:
    nf = _find_note(resolved, note_id)
    current = str(nf.metadata.get("status", ""))
    if current != "proposed":
        raise ApprovalError(f"cannot reject: status is {current!r}")
    nf.metadata["status"] = "draft"
    nf.metadata["updated_at"] = date.today()
    body = _set_review_notes(nf.body, reason) if reason else nf.body
    _atomic_write(nf.path, dump_note(nf.metadata, body))
    return nf.path


def deprecate(resolved: Resolved, note_id: str, reason: str | None = None) -> Path:
    nf = _find_note(resolved, note_id)
    current = str(nf.metadata.get("status", ""))
    if current != "validated":
        raise ApprovalError(f"cannot deprecate: status is {current!r}")
    nf.metadata["status"] = "deprecated"
    nf.metadata["updated_at"] = date.today()
    body = _set_review_notes(nf.body, reason) if reason else nf.body
    _atomic_write(nf.path, dump_note(nf.metadata, body))
    return nf.path
```

- [ ] **Step 4: Run tests to verify they pass**

```
pytest tests/application/test_approver.py -v
```
Expected: All 11 tests PASS

- [ ] **Step 5: Run ruff**

```
ruff check src/vault/application/approver.py
```
Expected: no output (clean)

- [ ] **Step 6: Commit**

```bash
git add src/vault/application/approver.py tests/application/test_approver.py
git commit -m "feat(approver): add propose/approve/reject/deprecate business logic"
```

---

## Task 3: Create `reviewer.py` — interactive terminal flow

**Files:**
- Create: `src/vault/application/reviewer.py`
- Create: `tests/application/test_reviewer.py`

- [ ] **Step 1: Write failing tests**

Create `tests/application/test_reviewer.py`:

```python
from datetime import date
from pathlib import Path

import pytest

from vault.application.approver import propose
from vault.application.creator import create_note
from vault.application.resolver import Resolved
from vault.application.reviewer import review
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import VaultLayout, read_note_file


@pytest.fixture
def proposed_note(tmp_path: Path) -> tuple[Resolved, str]:
    shared = tmp_path / "shared"
    VaultLayout(shared).scaffold()
    resolved = Resolved(
        shared_root=shared, project_root=None, project_name=None, active_scope="shared"
    )
    nid = create_note(resolved, NoteType.CONCEPT, "Test", [], date(2026, 5, 10))
    propose(resolved, nid)
    return resolved, nid


def test_review_accept_approves_and_promotes(proposed_note):
    resolved, nid = proposed_note
    review(resolved, nid, _prompt_fn=lambda _nf: ("a", None))
    path = resolved.shared_root / "concepts" / f"{nid}.md"
    nf = read_note_file(path)
    assert nf.metadata["status"] == "validated"


def test_review_reject_with_reason(proposed_note):
    resolved, nid = proposed_note
    review(resolved, nid, _prompt_fn=lambda _nf: ("r", "Needs more detail"))
    staging = VaultLayout(resolved.shared_root).staging()
    nf = read_note_file(next(staging.glob("*.md")))
    assert nf.metadata["status"] == "draft"
    assert "Needs more detail" in nf.body


def test_review_skip_makes_no_changes(proposed_note):
    resolved, nid = proposed_note
    review(resolved, nid, _prompt_fn=lambda _nf: ("s", None))
    staging = VaultLayout(resolved.shared_root).staging()
    nf = read_note_file(next(staging.glob("*.md")))
    assert nf.metadata["status"] == "proposed"
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/application/test_reviewer.py -v
```
Expected: FAIL with `ModuleNotFoundError: No module named 'vault.application.reviewer'`

- [ ] **Step 3: Create `reviewer.py`**

Create `src/vault/application/reviewer.py`:

```python
import sys
import termios
import tty
from collections.abc import Callable
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

from vault.application.approver import ApprovalError, approve, reject
from vault.application.lister import ShowError, show_note
from vault.application.resolver import Resolved
from vault.infrastructure.filesystem import NoteFile

_console = Console()

PromptFn = Callable[[NoteFile], tuple[str, str | None]]


def _read_key() -> str:
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        return sys.stdin.read(1).lower()
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def _default_prompt(nf: NoteFile) -> tuple[str, str | None]:
    tags = ", ".join(nf.metadata.get("tags") or [])
    body_preview = nf.body.strip()[:300]
    summary = (
        f"[bold]id:[/]     {nf.metadata.get('id', '')}\n"
        f"[bold]type:[/]   {nf.metadata.get('type', '')}  │  "
        f"[bold]status:[/] {nf.metadata.get('status', '')}\n"
        f"[bold]tags:[/]   {tags}\n"
        f"[bold]scope:[/]  {nf.metadata.get('project', '')}\n\n"
        f"{body_preview}"
    )
    _console.print(Panel(summary))
    _console.print(r"[bold]\[a][/] accept   [bold]\[r][/] reject   [bold]\[s][/] skip  › ", end="")
    key = _read_key()
    _console.print(key)
    if key == "r":
        reason_raw = Prompt.ask("Reason (optional, Enter to skip)", default="")
        return "r", reason_raw or None
    return key, None


def review(
    resolved: Resolved,
    note_id: str,
    *,
    _prompt_fn: PromptFn = _default_prompt,
) -> None:
    try:
        nf = show_note(resolved, note_id)
    except ShowError as e:
        raise ApprovalError(f"note not found: {note_id}") from e
    current = str(nf.metadata.get("status", ""))
    if current != "proposed":
        raise ApprovalError(f"cannot review: status is {current!r}")
    key, reason = _prompt_fn(nf)
    if key == "a":
        approve(resolved, note_id)
    elif key == "r":
        reject(resolved, note_id, reason=reason)
```

- [ ] **Step 4: Run tests to verify they pass**

```
pytest tests/application/test_reviewer.py -v
```
Expected: All 3 tests PASS

- [ ] **Step 5: Run ruff**

```
ruff check src/vault/application/reviewer.py
```
Expected: no output (clean)

- [ ] **Step 6: Commit**

```bash
git add src/vault/application/reviewer.py tests/application/test_reviewer.py
git commit -m "feat(reviewer): add interactive vault review flow"
```

---

## Task 4: Add five CLI commands to `main.py`

**Files:**
- Modify: `src/vault/cli/main.py`
- Create: `tests/cli/test_approval_commands.py`

- [ ] **Step 1: Write failing tests**

Create `tests/cli/test_approval_commands.py`:

```python
from pathlib import Path

import pytest
from typer.testing import CliRunner

from vault.cli.main import app

runner = CliRunner()


@pytest.fixture
def vault_env(tmp_path: Path, monkeypatch):
    shared = tmp_path / "vault"
    config = tmp_path / "config.toml"
    monkeypatch.setenv("VAULT_CONFIG_PATH", str(config))
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["init", "--shared", "--path", str(shared)])
    runner.invoke(app, ["new", "concept", "Test", "--scope", "shared", "--no-editor"])
    return shared


def test_propose_command(vault_env):
    result = runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    assert result.exit_code == 0
    from vault.infrastructure.filesystem import read_note_file
    nf = read_note_file(next((vault_env / "meta" / "staging").glob("*.md")))
    assert nf.metadata["status"] == "proposed"


def test_propose_wrong_status_exits_1(vault_env):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    result = runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    assert result.exit_code == 1


def test_approve_command(vault_env):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    result = runner.invoke(app, ["approve", "shared-concept-test", "--scope", "shared"])
    assert result.exit_code == 0
    assert list((vault_env / "concepts").glob("*.md"))


def test_reject_command_with_reason(vault_env):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    result = runner.invoke(
        app,
        ["reject", "shared-concept-test", "--scope", "shared", "--reason", "Needs work"],
    )
    assert result.exit_code == 0
    from vault.infrastructure.filesystem import read_note_file
    nf = read_note_file(next((vault_env / "meta" / "staging").glob("*.md")))
    assert "Needs work" in nf.body


def test_deprecate_command(vault_env):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    runner.invoke(app, ["approve", "shared-concept-test", "--scope", "shared"])
    result = runner.invoke(app, ["deprecate", "shared-concept-test", "--scope", "shared"])
    assert result.exit_code == 0
    from vault.infrastructure.filesystem import read_note_file
    nf = read_note_file(next((vault_env / "concepts").glob("*.md")))
    assert nf.metadata["status"] == "deprecated"


def test_deprecate_with_reason(vault_env):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    runner.invoke(app, ["approve", "shared-concept-test", "--scope", "shared"])
    result = runner.invoke(
        app,
        ["deprecate", "shared-concept-test", "--scope", "shared", "--reason", "Outdated"],
    )
    assert result.exit_code == 0
    from vault.infrastructure.filesystem import read_note_file
    nf = read_note_file(next((vault_env / "concepts").glob("*.md")))
    assert "Outdated" in nf.body


def test_review_command_delegates_to_reviewer(vault_env, monkeypatch):
    runner.invoke(app, ["propose", "shared-concept-test", "--scope", "shared"])
    import vault.cli.main as main_mod
    calls = []

    def fake_review(resolved, note_id, **kwargs):
        calls.append(note_id)

    monkeypatch.setattr(main_mod, "_review", fake_review)
    result = runner.invoke(app, ["review", "shared-concept-test", "--scope", "shared"])
    assert result.exit_code == 0
    assert calls == ["shared-concept-test"]
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/cli/test_approval_commands.py -v
```
Expected: FAIL with `Error: No such command 'propose'`

- [ ] **Step 3: Add imports to `main.py`**

Add these six lines to `src/vault/cli/main.py` after the existing application imports (after `from vault.application.promoter import ...`):

```python
from vault.application.approver import ApprovalError
from vault.application.approver import approve as _approve
from vault.application.approver import deprecate as _deprecate
from vault.application.approver import propose as _propose
from vault.application.approver import reject as _reject
from vault.application.reviewer import review as _review
```

- [ ] **Step 4: Add five commands to `main.py`**

Append these five commands to `src/vault/cli/main.py` after the existing `where` command:

```python
@app.command()
def propose(
    note_id: Annotated[str, typer.Argument(help="Note ID to submit for review")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Transition a draft note to proposed status."""
    try:
        resolved = _load_resolved(scope)
        _propose(resolved, note_id)
    except (ResolutionError, ApprovalError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(f"Proposed: {note_id}")


@app.command()
def review(
    note_id: Annotated[str, typer.Argument(help="Note ID to review interactively")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Interactively review a proposed note (accept / reject / skip)."""
    try:
        resolved = _load_resolved(scope)
        _review(resolved, note_id)
    except (ResolutionError, ApprovalError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e


@app.command()
def approve(
    note_id: Annotated[str, typer.Argument(help="Note ID to approve")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
) -> None:
    """Approve a proposed note: validate and promote it out of staging."""
    try:
        resolved = _load_resolved(scope)
        _approve(resolved, note_id)
    except (ResolutionError, ApprovalError, PromoteError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(f"Approved: {note_id}")


@app.command()
def reject(
    note_id: Annotated[str, typer.Argument(help="Note ID to reject")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
    reason: Annotated[
        str | None, typer.Option("--reason", help="Reason for rejection")
    ] = None,
) -> None:
    """Reject a proposed note: return it to draft status."""
    try:
        resolved = _load_resolved(scope)
        _reject(resolved, note_id, reason=reason)
    except (ResolutionError, ApprovalError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(f"Rejected: {note_id}")


@app.command()
def deprecate(
    note_id: Annotated[str, typer.Argument(help="Note ID to deprecate")],
    scope: Annotated[str | None, typer.Option("--scope")] = None,
    reason: Annotated[
        str | None, typer.Option("--reason", help="Reason for deprecation")
    ] = None,
) -> None:
    """Mark a validated note as deprecated."""
    try:
        resolved = _load_resolved(scope)
        _deprecate(resolved, note_id, reason=reason)
    except (ResolutionError, ApprovalError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1) from e
    typer.echo(f"Deprecated: {note_id}")
```

- [ ] **Step 5: Run tests to verify they pass**

```
pytest tests/cli/test_approval_commands.py -v
```
Expected: All 7 tests PASS

- [ ] **Step 6: Run full test suite + ruff**

```
pytest --tb=short -q
ruff check src/vault/
```
Expected: All tests PASS, ruff clean

- [ ] **Step 7: Commit**

```bash
git add src/vault/cli/main.py tests/cli/test_approval_commands.py
git commit -m "feat(cli): add propose/review/approve/reject/deprecate commands"
```
