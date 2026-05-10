import re
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from pydantic import ValidationError

from vault.application.resolver import Resolved
from vault.domain.note import note_from_dict
from vault.domain.note_type import NoteType
from vault.infrastructure.filesystem import NoteFile, list_note_files, read_note_file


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
    else:
        report.errors.append((Path("."), "no vault root found for active scope"))
        return report

    note_files: dict[Path, NoteFile] = {}
    all_ids: set[str] = set()
    for root in roots:
        for p in list_note_files(root, include_staging=True):
            try:
                nf = read_note_file(p)
            except Exception as e:
                report.errors.append((p, f"read error: {e}"))
                continue
            note_files[p] = nf
            sub = validate_path(p)
            report.errors.extend(sub.errors)
            report.warnings.extend(sub.warnings)
            if isinstance(nf.metadata.get("id"), str):
                all_ids.add(nf.metadata["id"])

    errored = {path for path, _ in report.errors}
    for p, nf in note_files.items():
        if p in errored:
            continue
        for ref in nf.metadata.get("related") or []:
            if ref not in all_ids:
                report.warnings.append(
                    (Severity.WARNING, f"{p}: unresolved related id {ref!r}")
                )
    return report
