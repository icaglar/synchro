from pathlib import Path

from vault.application.resolver import Resolved
from vault.application.validator import (
    Severity,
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
    body = "## Definition\nA token.\n## Why it matters\nx\n## Examples\nx\n## Pitfalls\nx\n"
    write_note_file(p, VALID_FRONTMATTER, body)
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
    all_sections = "## Definition\nx\n## Why it matters\nx\n## Examples\nx\n## Pitfalls\nx\n"
    write_note_file(shared / "concepts" / "ok.md", VALID_FRONTMATTER, all_sections)
    bad = {**VALID_FRONTMATTER, "id": "wrong-id-format"}
    write_note_file(shared / "concepts" / "bad.md", bad, "body")
    res = Resolved(shared_root=shared, project_root=None, project_name=None, active_scope="shared")
    report = validate_vault(res)
    assert report.errors  # bad.md should produce errors
