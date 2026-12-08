---
name: omp-memory
description: Interact with Open Memory Protocol (OMP) memories stored in Claude Code's markdown-on-disk backend. Use when the user asks to list, search, read, create, update, delete, or export memories, work with memory recall/lookup, or interact with the omp-claude-code CLI/MCP adapter. Triggers on "memory", "recall", "remember this", "forget memory", "list memories", "omp", or "open memory protocol".
---

# OMP Memory — Claude Code Adapter (Skill)

CLI binding for the OMP runtime (`remember`/`recall`/`lookup`/`forget`) over Claude Code's markdown store (`~/.claude/projects/<dashed>/memory/`). This skill is the CLI counterpart to the MCP server (`omp-claude-code serve`); both hit the same `ClaudeMemoryStore` and are interchangeable.

## When to use this skill vs MCP

- **This skill (CLI):** you have a shell, want `Bash` one-liners, scripts, or the user asked for CLI commands. Works without an MCP client. Prefer it for bulk operations, CI, and when you need `jq` pipelines.
- **MCP:** the harness exposes `omp_*` tools (`omp_recall`, `omp_remember`, etc.). Same backend, same shapes.

Pick one per turn; don't mix CLI and MCP calls for the same operation.

## Quick start

The binary is `omp-claude-code` (installed via `pip install -e tools/adapters/claude-code` or `uvx --with-editable ./tools/adapters/claude-code`). From the project root the memory dir is auto-detected from `git rev-parse --show-toplevel` → `~/.claude/projects/<dashed>/memory/`; override with `--memory-dir`.

```bash
omp-claude-code --help
omp-claude-code doctor                  # detection + counts (project or global)
omp-claude-code info --json | jq .      # capability (origin, profiles, runtime decl)
```

When running from an `uvx` isolated venv, always pass the path:

```bash
uvx --with-editable ./tools/adapters/claude-code python -m claude_code_adapter list
uvx --with-editable ./tools/adapters/claude-code python -m claude_code_adapter recall "status updates" --tags team-process --json
```

## Global options (before subcommand)

```
--memory-dir PATH   # default: auto-detect, else $CLAUDE_MEMORY_DIR / $OMP_MEMORY_DIR, else ./memory
--origin TEXT       # override manifest origin (default claude-code:<dashed> or claude-code:local-<hash>)
--scope TEXT        # default scope tag for new memories
```

All examples below omit these when auto-detect is correct. Add `--memory-dir /path` if you target a non-project directory.

## Command reference

All commands have `--help`. JSON output (`--json`) matches MCP tool shapes exactly.

| CLI | MCP equivalent | Purpose |
|---|---|---|
| `list [--limit 50] [--offset 0] [--json] [--raw] [-v]` | `omp_list_memories` | Paginated list, most-recent first. Human mode prints full UUID + title + tags + body preview (copy the UUID into `get`/`lookup`/`forget`). |
| `recall <query> [--tags A,B] [--path-prefix P] [--created-after ISO] [--created-before ISO] [--valid-at ISO] [--limit 10] [--json] [-v]` / alias `search` | `omp_recall` | Free-text search (token overlap in title/body/tags/path + recency). Filters: `tags` (all must match, repeatable), `path_prefix`, `created_*`, `valid_at` (exclude expired). |
| `lookup <uuid> [--rev REV] [--origin ORIGIN] [--json] [--raw]` / aliases `get`, `show` | `omp_lookup` | Exact fetch by identifier. `--raw` emits interchange (full frontmatter) rather than runtime harness shape. `not_found` → exit 1. |
| `remember [--body TEXT \| --body-file PATH \| stdin] [--title TEXT] [--tags A,B] [--path REL] [--media-type MIME] [--valid-from ISO] [--valid-until ISO] [--links JSON] [--evidence JSON] [--extra JSON] [--provenance-hint JSON] [--identifier UUID --supersedes REV[,REV2]] [--idempotency-key KEY] [--json] [-v]` / aliases `add`, `create` | `omp_remember` | Create (no `--identifier`) → `created {identifier,rev,path}`. Revise (`--identifier` + `--supersedes` = current `rev`) → `updated` or `rejected: stale`. |
| `forget <uuid> [--reason user_request|legal|retention_expiry|error] [--rev REV] [--idempotency-key KEY] [--json]` / aliases `delete`, `erase`, `rm` | `omp_forget` | Erase + tombstone (`<memory>/.omp/tombstones/<id>.json`) + `MEMORY.md` prune. Anti-resurrection on subsequent `remember`. |
| `export [-o FILE] [--no-bodies] [--json]` | `omp_export` | Snapshot `{manifest, memories, tombstones}` with `copy` intent. `--no-bodies` replaces bodies with `[stub]` placeholders. |
| `info`, `doctor`, `serve` | `omp_info`, —, MCP stdio | Capability declaration, diagnostics, MCP server entrypoint. |

## Recipes

### List → copy UUID → get

```bash
omp-claude-code list
# 7af2f7b1-2c23-4b07-a5af-79e56444458f  User's name is Gabe Goodhart  [user]
# eea95664-7dce-56ff-b257-a0a013f16e80  User prefers box-and-line slides …  [user]

omp-claude-code get 7af2f7b1-2c23-4b07-a5af-79e56444458f
omp-claude-code get 7af2f7b1-2c23-4b07-a5af-79e56444458f --json | jq .
omp-claude-code get 7af2f7b1-2c23-4b07-a5af-79e56444458f --raw | jq .  # interchange

# JSON pipeline (jq required):
omp-claude-code list --json | jq -r '.memories[].identifier'
omp-claude-code recall "status updates" --json | jq -r '.results[].memory.identifier'
```

### Recall with filters

```bash
omp-claude-code recall "status updates" --tags team-process --path-prefix notes/ --limit 5
omp-claude-code recall "status updates" --tags team-process --json | jq .
# all memories with both tags:
omp-claude-code recall "API" --tags reference,project --json
# time-bounded:
omp-claude-code recall "workaround" --created-after 2026-12-01T00:00:00Z --valid-at 2026-12-31T00:00:00Z
```

### Remember from various sources

```bash
# inline
omp-claude-code remember --body "Status updates Fridays from Sep 15." --title "Status updates move to Friday" --tags preference,team-process
# file
omp-claude-code remember --body-file ./notes/draft.md --title "Draft" --path notes/draft.md
# stdin (pipe)
echo "piped note" | omp-claude-code remember --title "from stdin" --tags user
cat body.md | omp-claude-code --memory-dir ./memory remember --title "cat"

# with JSON extensions:
omp-claude-code remember --body "hello" --links '[{"target":"abc-uuid","rel":"relates_to"}]' --json
omp-claude-code remember --body "hello" --evidence '[{"ref":"transcripts/2026-09-15#turn-14","relation":"stated"}]'
omp-claude-code remember --body "hello" --extra '{"myapp.priority": 3}'

# revision (read rev first, then supersede it):
rev=$(omp-claude-code get $ID --json | jq -r '.results[0].memory.rev')
omp-claude-code remember --body "Status updates Fridays from Sep 15. They were Tuesdays before." --identifier $ID --supersedes $rev
```

Exit codes: `0` on `created`/`updated`, `1` on `rejected: stale|unknown_identifier|forgotten|invalid` (still prints JSON receipt), `2` on usage/JSON-parse errors.

### Forget and export

```bash
omp-claude-code forget 7af2f7b1-2c23-4b07-a5af-79e56444458f --reason user_request
omp-claude-code forget $ID --rev $OLD_REV  # erase one revision only, keep identifier
omp-claude-code export -o snapshot.json
omp-claude-code export --no-bodies | jq '.memories | length'
```

## Output guidance for agents

- Prefer `list --json` / `recall --json` when you need structured data; pipe through `jq` for follow-ups. Human mode is for terminal display only (preview lines are truncated).
- `list` and `recall` human output now prints the full UUID so it can be copied into `get`/`lookup` — do not truncate it when relaying IDs.
- `lookup` human output prints header fields then `---` then full body; for large bodies in automated flows use `--json` or `--raw`.
- All JSON shapes match the MCP tools, so a workflow proven with CLI works unchanged via MCP.

## Files on disk

```
<memory_dir>/
  MEMORY.md                      # one line per memory: - [Title](path) — snippet (capped ~200 lines/25KB)
  <slug or uuid>.md              # one file per memory: YAML frontmatter (identifier, rev, checksum, provenance…) + body
  .omp/
    tombstones/<identifier>.json  # forget tombstones (anti-resurrection)
    idempotency.json             # remember/forget dedup keys
```

Existing Claude frontmatter (`name`/`description`/`metadata.type`) is preserved under `extra` and re-serialized so Claude's native `type: user|feedback|project|reference` remains readable.

## Diagnostics

```bash
omp-claude-code doctor          # git root → dashed → detected dir → counts
omp-claude-code info            # {protocol_version, origin, memory_dir, profiles, runtime.calls, store}
uvx --with-editable ./tools/adapters/claude-code python -m claude_code_adapter doctor
```

If `list` throws `AttributeError` on `provenance`, ensure `pyyaml` is installed (`pip install -e ./tools/adapters/claude-code` pulls it) — the adapter falls back to a minimal parser otherwise, but `pyyaml` is preferred.
