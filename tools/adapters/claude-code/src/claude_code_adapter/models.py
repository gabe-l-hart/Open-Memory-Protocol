"""OMP memory models for the Claude Code adapter.

Implements the field table of SPEC.md 1.3 plus runtime v0.1 additions
(rev, ancestors, consent, risk, etc.) as dataclasses with helpers for
the two projections (interchange / runtime) defined in SPEC 3.4.
"""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def is_iso(s: str | None) -> bool:
    if not s:
        return False
    try:
        datetime.fromisoformat(s.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def synth_identifier(origin: str, path: str) -> str:
    """Deterministic UUID5 for legacy files that lack an identifier."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{origin}/{path}"))


def new_rev() -> str:
    """8-hex rev id (opaque, unique within memory)."""
    return uuid.uuid4().hex[:8]


def compute_checksum(
    *,
    identifier: str,
    version: Any | None,
    created_at: str,
    updated_at: str | None,
    media_type: str,
    body: str,
    scope: list[str] | None = None,
    access: dict[str, Any] | None = None,
) -> str:
    """SPEC.md U-1 plus runtime 5.2 rule 5 extension.

    Hash order: identifier LF version? LF created_at LF updated_at? LF media_type LF body
    + optional canonical scope/access JSON LF (runtime rule 5 uses RFC8785; we use
      compact sorted JSON as approximation — verification is internal only).
    """
    import json

    parts: list[bytes] = []
    for val in (identifier, version, created_at, updated_at, media_type):
        if val is None:
            continue
        s = str(val) if not isinstance(val, str) else val
        parts.append(s.encode("utf-8") + b"\n")
    parts.append(body.encode("utf-8"))
    # Runtime 5.2 rule 5: cover scope+access as minting origin set them
    # (only when present; minimal profile omits both and covers {})
    # We include when either present so checksum binds scope.
    if scope or access:
        blob = json.dumps(
            {"scope": scope or [], "access": access or {}},
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        parts.append(b"\n" + blob.encode("utf-8") + b"\n")
    h = hashlib.sha256(b"".join(parts)).hexdigest()
    return f"sha256:{h}"


# ---------------------------------------------------------------------------
# Memory dataclass
# ---------------------------------------------------------------------------

@dataclass
class Memory:
    """One OMP memory as stored on disk (frontmatter + body)."""

    identifier: str
    body: str
    created_at: str
    media_type: str = "text/markdown"
    path: str | None = None
    title: str | None = None
    protocol_version: str | None = "0.6"
    tags: list[str] | None = None
    scope: list[str] | None = None
    valid_from: str | None = None
    valid_until: str | None = None
    version: Any | None = None  # scalar int/str per I-4 (informational)
    rev: str | None = None
    ancestors: list[str] | None = None
    updated_at: str | None = None
    checksum: str | None = None
    provenance: list[dict[str, Any]] | None = None
    evidence: list[Any] | None = None
    links: list[dict[str, Any]] | None = None
    weight: float | None = None
    stub: bool | None = None
    consent: str | None = None  # explicit|implicit|terms|none
    risk: str | None = None  # none|sensitive|flagged
    access: dict[str, Any] | None = None
    use_constraints: list[str] | None = None
    # extensions (dot-prefixed via I-21) + unknown frontmatter preserved here
    extra: dict[str, Any] = field(default_factory=dict)
    # not serialized: filesystem bookkeeping
    _file: Path | None = None
    _origin: str | None = None

    # ------------------------------------------------------------------
    # Checks
    # ------------------------------------------------------------------

    def is_expired(self, at: str | None = None) -> bool:
        if not self.valid_until:
            return False
        needle = at or now_iso()
        try:
            v = datetime.fromisoformat(self.valid_until.replace("Z", "+00:00"))
            n = datetime.fromisoformat(needle.replace("Z", "+00:00"))
            return n > v
        except ValueError:
            return False

    def is_stub(self) -> bool:
        return bool(self.stub)

    @property
    def auditable(self) -> bool:
        """SPEC I-13 derived: true when traceable to accountable human."""
        if not self.provenance:
            return False
        # Defensive: provenance may be malformed (fallback YAML without PyYAML,
        # or legacy string entries). Only dict entries count; non-list is ignored.
        prov = self.provenance if isinstance(self.provenance, list) else []
        has_human = any(isinstance(p, dict) and p.get("kind") == "human" for p in prov)
        if not has_human:
            return False
        # If derived (evidence with derived/inferred or derived_from link), evidence required
        is_derived = False
        if self.evidence:
            for e in self.evidence:
                if isinstance(e, dict) and e.get("relation") in ("derived", "inferred"):
                    is_derived = True
        if self.links:
            for lk in self.links:
                if isinstance(lk, dict) and lk.get("rel") == "derived_from":
                    is_derived = True
        if is_derived and not self.evidence:
            return False
        return True

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_interchange(self) -> dict[str, Any]:
        """Full interchange form (manifest fields in caller)."""
        d: dict[str, Any] = {
            "identifier": self.identifier,
            "protocol_version": self.protocol_version,
            "path": self.path,
            "title": self.title,
            "media_type": self.media_type,
            "tags": self.tags,
            "scope": self.scope,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "valid_from": self.valid_from,
            "valid_until": self.valid_until,
            "version": self.version,
            "rev": self.rev,
            "ancestors": self.ancestors,
            "checksum": self.checksum,
            "provenance": self.provenance,
            "evidence": self.evidence,
            "links": self.links,
            "weight": self.weight,
            "stub": self.stub,
            "body": self.body,
        }
        # runtime additions
        if self.consent:
            d["consent"] = self.consent
        if self.risk:
            d["risk"] = self.risk
        if self.access:
            d["access"] = self.access
        if self.use_constraints:
            d["use_constraints"] = self.use_constraints
        # extensions
        for k, v in self.extra.items():
            d[k] = v
        # prune None / empty containers where protocol expects omission
        return {k: v for k, v in d.items() if v is not None and v != [] and v != {}}

    def to_runtime(self, *, harness: bool = True) -> dict[str, Any]:
        """Runtime projection (SPEC 3.4 / runtime Part 1).

        harness=True  -> harness shape (default for MCP tools)
        harness=False -> model shape (tokens matter)
        """
        # Never: scope, access, checksum, tombstones
        d: dict[str, Any] = {
            "identifier": self.identifier,
            "media_type": self.media_type,
            "body": self.body,
        }
        if self.rev:
            # harness always, model only when it may revise (caller adds)
            d["rev"] = self.rev
        if harness and self.ancestors:
            d["ancestors"] = self.ancestors
        if self.title:
            d["title"] = self.title
        if self.tags:
            d["tags"] = self.tags
        if self.path and harness is False:
            # model: path MAY be shown (omitted by default); harness: may be shown
            pass
        if harness and self.path:
            d["path"] = self.path
        if harness and self.created_at:
            d["created_at"] = self.created_at
        if harness and self.updated_at:
            d["updated_at"] = self.updated_at
        if self.valid_from:
            d["valid_from"] = self.valid_from
        if self.valid_until:
            d["valid_until"] = self.valid_until
        if harness and self.version is not None:
            d["version"] = self.version
        if harness and self.weight is not None:
            d["weight"] = self.weight
        if self.stub:
            d["stub"] = self.stub
        if self.consent and harness:
            d["consent"] = self.consent
        if self.risk and harness:
            d["risk"] = self.risk
        if self.provenance:
            d["provenance"] = self.provenance
        if self.evidence:
            d["evidence"] = self.evidence
        if self.links:
            d["links"] = self.links
        if self.protocol_version and harness:
            d["protocol_version"] = self.protocol_version
        # derived field
        d["auditable"] = self.auditable
        # preserve dot-prefixed extensions
        for k, v in self.extra.items():
            if "." in k:
                d[k] = v
        return d

    def to_frontmatter(self) -> dict[str, Any]:
        """Fields to persist as YAML frontmatter (OMP + preserved)."""
        fm: dict[str, Any] = {}
        fm["identifier"] = self.identifier
        if self.protocol_version:
            fm["protocol_version"] = self.protocol_version
        if self.title:
            fm["title"] = self.title
        fm["media_type"] = self.media_type
        if self.tags:
            fm["tags"] = self.tags
        if self.scope:
            fm["scope"] = self.scope
        fm["created_at"] = self.created_at
        if self.updated_at:
            fm["updated_at"] = self.updated_at
        if self.valid_from:
            fm["valid_from"] = self.valid_from
        if self.valid_until:
            fm["valid_until"] = self.valid_until
        if self.version is not None:
            fm["version"] = self.version
        if self.rev:
            fm["rev"] = self.rev
        if self.ancestors:
            fm["ancestors"] = self.ancestors
        if self.checksum:
            fm["checksum"] = self.checksum
        if self.provenance:
            fm["provenance"] = self.provenance
        if self.evidence:
            fm["evidence"] = self.evidence
        if self.links:
            fm["links"] = self.links
        if self.weight is not None:
            fm["weight"] = self.weight
        if self.stub:
            fm["stub"] = self.stub
        if self.consent:
            fm["consent"] = self.consent
        if self.risk:
            fm["risk"] = self.risk
        if self.access:
            fm["access"] = self.access
        if self.use_constraints:
            fm["use_constraints"] = self.use_constraints
        # preserved + extensions
        for k, v in self.extra.items():
            fm[k] = v
        return fm


@dataclass
class Tombstone:
    identifier: str
    created_at: str  # from covered memory
    forgotten_at: str
    reason: str  # user_request|legal|retention_expiry|error
    provenance: list[dict[str, Any]]
    rev: str | None = None
    origin: str | None = None
    checksum: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "identifier": self.identifier,
            "created_at": self.created_at,
            "media_type": "text/plain",
            "body": "",
            "tombstone": True,
            "forgotten_at": self.forgotten_at,
            "reason": self.reason,
            "provenance": self.provenance,
        }
        if self.rev:
            d["rev"] = self.rev
        if self.origin:
            d["origin"] = self.origin
        if self.checksum:
            d["checksum"] = self.checksum
        return d
