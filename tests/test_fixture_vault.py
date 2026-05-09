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
