import sys
import termios
import tty
from collections.abc import Callable

from rich.console import Console
from rich.markup import escape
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
    body_preview = escape(nf.body.strip()[:300])
    summary = (
        f"[bold]id:[/]     {nf.metadata.get('id', '')}\n"
        f"[bold]type:[/]   {nf.metadata.get('type', '')}  │  "
        f"[bold]status:[/] {nf.metadata.get('status', '')}\n"
        f"[bold]tags:[/]   {tags}\n"
        f"[bold]scope:[/]  {nf.metadata.get('project', '')}\n\n"
        f"{body_preview}"
    )
    _console.print(Panel(summary))
    _prompt = r"[bold]\[a][/] accept   [bold]\[r][/] reject   [bold]\[s][/] skip  › "
    while True:
        _console.print(_prompt, end="")
        key = _read_key()
        _console.print(key)
        if key in ("a", "r", "s"):
            break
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
    elif key not in ("s",):
        raise ApprovalError(f"unknown key: {key!r}")
