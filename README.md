# vault-cli

Atomic-note knowledge vault for codified engineering knowledge. Hybrid topology (shared central vault + per-project `.vault/`), six note types (concept, decision/ADR, edge-case, anti-pattern, regulation, pattern), strict frontmatter validation, single staging area.

## Install

```bash
pipx install vault-cli
```

## Quickstart

```bash
# 1. Create the shared vault
vault init --shared --path ~/vault

# 2. Inside any project repo, create a project vault
cd ~/code/myrepo
vault init --project

# 3. Draft a new concept (lands in staging)
vault new concept "JWT" --tag auth

# 4. List drafts
vault list

# 5. Promote it out of staging
vault promote shared-concept-jwt

# 6. Validate the entire active vault
vault validate --all
```

## Commands

| Command | Purpose |
|---------|---------|
| `vault init --shared --path <dir>` | Create the central shared vault |
| `vault init --project [--name N]` | Create a project-local `.vault/` |
| `vault new <type> "<title>"` | Draft a new note in staging |
| `vault list [--type T] [--status S] [--tag X]` | List notes |
| `vault show <id>` | Render a single note |
| `vault validate [<path>\|--all]` | Schema + cross-ref check |
| `vault link <id-a> <id-b>` | Bidirectional related link |
| `vault unlink <id-a> <id-b>` | Remove a related link |
| `vault edit <id> [--no-editor]` | Open in `$EDITOR` |
| `vault promote <id>` | Move a staged note to its typed folder |
| `vault where` | Show resolved shared + project paths |

All commands accept `--scope shared|project` and (where applicable) `--json`.

## Spec

See [docs/superpowers/specs/2026-05-09-vault-foundation-design.md](docs/superpowers/specs/2026-05-09-vault-foundation-design.md).
