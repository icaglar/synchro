from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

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
    root: Path,
    note_type: NoteType | None = None,
    include_staging: bool = False,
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
    staging_path = Path(_STAGING[0]) / _STAGING[1]
    for folder in [*(Path(f) for f in FOLDER.values()), staging_path]:
        folder_path = root / folder
        if folder_path.is_dir():
            yield from folder_path.glob("*.md")
