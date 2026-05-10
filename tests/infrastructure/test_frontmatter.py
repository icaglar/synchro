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
