"""OMP Claude Code adapter — filesystem (markdown-on-disk) backend for OMP runtime.

Implements SPEC.md v0.6 (minimal + markdown-loading profiles) on top of
Claude Code's auto-memory layout (~/.claude/projects/<dashed>/memory/).

See README.md for usage.
"""
from claude_code_adapter.store import ClaudeMemoryStore, detect_memory_dir

__all__ = ["ClaudeMemoryStore", "detect_memory_dir"]

__version__ = "0.1.0"
