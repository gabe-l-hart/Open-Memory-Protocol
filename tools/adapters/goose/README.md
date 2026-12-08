# omp-goose: Open Memory Protocol memory for goose

A goose plugin that gives stock goose memory through the Open Memory Protocol runtime ([RUNTIME.md](../../../RUNTIME.md) v0.1) over a local OMP store ([SPEC.md](../../../SPEC.md) v0.6.1). It's a sprint prototype, not production code.

| OMP call | How goose gets it |
| --- | --- |
| `observe` (4.6) | A `UserPromptSubmit` hook keeps what the user typed. It skips slash commands, very short messages and repeats. |
| `decorate` (4.6) | Only at session start: the MCP server's instructions carry the newest memories (up to 20, 4000 characters), marked as data. |
| `remember`, `recall`, `lookup` (4.1–4.3) | MCP tools `omp_remember`, `omp_recall` and `omp_lookup`, prefixed like the Claude Code adapter's. Results use the model projection (Part 1), plus `rev`. |
| `forget` (4.4) | Harness-only: `omp-goose forget <identifier>`. Never an agent tool. |
| Capability declaration (4.7) | In the server's instructions, and from `omp-goose info`. |

## Install

Link or copy this directory into a project's `.agents/plugins/` (or goose's user plugin directory). goose then starts the MCP server and runs the hook, both through `uvx`:

```sh
mkdir -p .agents/plugins && ln -s /path/to/tools/adapters/goose .agents/plugins/omp-goose
```

The store is one JSON Lines file at `$OMP_GOOSE_STORE`, or `~/.local/share/omp-goose/store.jsonl` by default.

```sh
uvx --from . omp-goose list                         # what's remembered
uvx --from . omp-goose import-goose ~/.config/goose/memory   # goose's built-in memory, as OMP memories
uvx --from . omp-goose export --out export.json     # an OMP inline export (SPEC 4.1)
uvx --from . omp-goose import export.json           # tombstones first, then memories
uvx --from . omp-goose forget <identifier>          # seal it (below)
```

## Findings for the spec

- **Per-turn `decorate` isn't possible from a goose plugin.** goose's hooks only notify: a hook's stdout can become a banner, but it never reaches the model. Only goose's in-process extensions can add context every turn. So the plugin decorates once, at session start. A harness can decorate per turn if its hook can return context for the model (Claude Code's `additionalContext`, for example). A harness that drives goose over ACP can also do it, because it writes the prompt itself.
- **`observe` is easy from hooks, but deciding what to keep is the hard part.** This prototype keeps every substantive message the user types. A real observer needs judgment, as RUNTIME 4.6 says.
- **Forget seals; it doesn't erase.** RUNTIME 3.4 says forget erases content. Here, a forgotten memory is never recalled, looked up or exported again, its tombstone travels in every export, and an older copy can't bring it back. Its line stays in the log, though. There are two reasons. Erasing an origin memory corrupts the lineage of memories derived from it. And some people deliberately won't build a system that erases a user's text. The capability declaration says so with `"forget_erases": false`. We'd like the protocol to allow sealing as a conforming forget.
- **goose's built-in memory has no author.** Imported entries carry only a `system` `imported` provenance entry, never a guessed human (SPEC 3.1).

## Compared with the Claude Code adapter

[`../claude-code`](../claude-code) wraps Claude Code's markdown memory; this one keeps its own store, because goose's built-in memory has no identifiers or history to wrap. Two differences are open questions for the spec:

- **Forget.** The Claude Code adapter deletes the file and writes a tombstone; this one seals. Both stop the memory being served, exported or re-imported.
- **Export shape.** The Claude Code adapter exports `{manifest, memories, tombstones}`, as RUNTIME.md's example does; this one writes SPEC 4.1's inline form, with manifest fields at the top level. `omp-goose import` reads both.

## Develop

```sh
uv sync && uv run pytest
```
