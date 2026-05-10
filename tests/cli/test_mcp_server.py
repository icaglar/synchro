import json
import os
import pytest
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from vault.infrastructure.vector_store import open_db, upsert_note

DIM = 384


@pytest.fixture
def mcp_env(tmp_path):
    root = tmp_path / "vault"
    root.mkdir()
    (root / ".vault-root").touch()
    note = root / "shared-concept-jwt.md"
    note.write_text(
        "---\nid: shared-concept-jwt\ntype: concept\ntitle: JWT\n"
        "status: validated\ntags: [auth]\ncreated_at: '2026-05-10'\n"
        "updated_at: '2026-05-10'\nproject: shared\n"
        "source:\n  type: manual\n  evidence: []\n"
        "schema_version: '1.0'\nrelated: []\n---\n\nJSON Web Token.\n",
        encoding="utf-8",
    )
    db = open_db(root / "vault.db")
    upsert_note(
        db,
        "shared-concept-jwt",
        str(note),
        "concept",
        "shared",
        "validated",
        "2026-05-10T00:00:00Z",
        note.stat().st_mtime,
        [0.5] * DIM,
    )
    db.close()
    config = tmp_path / "config.toml"
    config.write_text(f'shared_path = "{root}"\n', encoding="utf-8")
    env = dict(os.environ)
    env["VAULT_CONFIG_PATH"] = str(config)
    return env


async def test_mcp_tools_list(mcp_env):
    params = StdioServerParameters(command="uv", args=["run", "vault", "mcp"], env=mcp_env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
    names = {t.name for t in tools.tools}
    assert "search_notes" in names
    assert "get_note" in names


async def test_mcp_get_note(mcp_env):
    params = StdioServerParameters(command="uv", args=["run", "vault", "mcp"], env=mcp_env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("get_note", {"note_id": "shared-concept-jwt"})
    data = json.loads(result.content[0].text)
    assert data["id"] == "shared-concept-jwt"
    assert data["path"]  # non-empty path
    assert "JWT" in data["content"]
