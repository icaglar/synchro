import os
import subprocess
from pathlib import Path

from vault.application.lister import ShowError, show_note
from vault.application.resolver import Resolved


class EditError(Exception):
    pass


def resolve_note_path(resolved: Resolved, note_id: str) -> Path:
    try:
        nf = show_note(resolved, note_id)
    except ShowError as e:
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
