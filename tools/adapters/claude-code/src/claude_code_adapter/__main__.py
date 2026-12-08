"""CLI entrypoint: omp-claude-code serve / info / doctor."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from claude_code_adapter.store import detect_memory_dir, dashed_for_path
from claude_code_adapter import __version__


def cmd_serve(args: argparse.Namespace) -> None:
    from claude_code_adapter.server import run

    run(memory_dir=args.memory_dir, origin=args.origin, scope_default=args.scope)


def cmd_info(args: argparse.Namespace) -> None:
    from claude_code_adapter.store import ClaudeMemoryStore
    from claude_code_adapter.server import _resolve_memory_dir

    md = _resolve_memory_dir(args.memory_dir)
    store = ClaudeMemoryStore(md, origin=args.origin, scope_default=args.scope)
    info = store.capability()
    info["memory_dir_exists"] = md.is_dir()
    info["memory_count"] = len(store.load_all()) if md.is_dir() else 0
    info["version"] = __version__
    print(json.dumps(info, indent=2))


def cmd_doctor(args: argparse.Namespace) -> None:
    from claude_code_adapter.store import ClaudeMemoryStore
    from claude_code_adapter.server import _resolve_memory_dir

    cwd = Path.cwd()
    print(f"omp-claude-code {__version__}")
    print(f"cwd: {cwd}")
    try:
        import mcp  # type: ignore

        print(f"mcp: {mcp.__version__}")
    except Exception:
        print("mcp: not installed")
    print(f"python: {sys.version.split()[0]}")

    git_root = None
    try:
        import subprocess

        out = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=cwd, stderr=subprocess.DEVNULL, text=True).strip()
        if out:
            git_root = out
            print(f"git root: {git_root}")
            print(f"dashed: {dashed_for_path(Path(git_root))}")
    except Exception as e:
        print(f"git root: (none: {e})")

    detected = detect_memory_dir()
    print(f"detected memory_dir: {detected or '(none)'}")
    for cand in [Path.home() / ".claude" / "CLAUDE.md", Path.home() / ".claude" / "projects"]:
        print(f"  {cand}: {'exists' if cand.exists() else 'missing'}")

    md = _resolve_memory_dir(args.memory_dir)
    print(f"resolved memory_dir: {md} ({'exists' if md.is_dir() else 'missing'})")
    if md.is_dir():
        store = ClaudeMemoryStore(md, origin=args.origin, scope_default=args.scope)
        memories = store.load_all()
        print(f"memories: {len(memories)}")
        for m in memories[:10]:
            print(f"  - {m.identifier[:8]}  {m.title or m.path}  tags={m.tags}  rev={m.rev}")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="omp-claude-code", description="OMP adapter for Claude Code markdown memory")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--memory-dir", default=None, help="Memory directory (default: auto-detect Claude project or ./memory)")
    p.add_argument("--origin", default=None, help="Override manifest origin (default: derived from memory_dir)")
    p.add_argument("--scope", dest="scope", default=None, help="Default scope tag for new memories")

    sub = p.add_subparsers(dest="cmd")
    s_serve = sub.add_parser("serve", help="Run MCP stdio server (default)")
    s_serve.set_defaults(func=cmd_serve)
    s_info = sub.add_parser("info", help="Print capability declaration as JSON")
    s_info.set_defaults(func=cmd_info)
    s_doctor = sub.add_parser("doctor", help="Show detection and config diagnostics")
    s_doctor.set_defaults(func=cmd_doctor)

    args = p.parse_args(argv)
    func = getattr(args, "func", None)
    if func is None:
        # default to serve
        cmd_serve(args)
    else:
        func(args)


if __name__ == "__main__":
    main()
