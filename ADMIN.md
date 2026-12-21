# Open Memory Protocol: Binding Administration (v0.1 draft)

**Draft v0.1, 2026-12-10.** Prepared for the exchange-and-runtime working group. Not an adopted OMP standard. Companions: [SPEC.md](SPEC.md), [RUNTIME.md](RUNTIME.md), [agreed decisions](working-group/exchange-and-runtime/2026-11-09-working-spec-v0.6-decisions.md), [open questions](working-group/exchange-and-runtime/2026-11-09-working-spec-v0.6-notes.md), [threat model](working-group/exchange-and-runtime/2026-10-14-threat-model.md).

---

This document defines how an Agent Harness binds to a Memory System. The binding establishes values for all trust-sensitive fields (RUNTIME.md 1.2) that the model MUST NOT control. Model output is data; values for these fields MUST come from the binding or the memory system, never from the model.

The binding is expressed as **client-side configuration** held by the harness. In deployments requiring server-side authorization (revocation, space grants, import mappings), a **token** authenticates the accountable user and carries their authorized scopes. The memory system enforces authorization against a per-subject index.

Profiles determine which binding capabilities are required. Minimal and Audit are SPEC.md Part 6's; Shared-Memory is RUNTIME.md Part 7's shared memory profile; Access-Controlled is defined here (2.3) and is not yet named in either document.

## Example

**One binding, three writes.** A team memory system serves a coding harness. The administrator creates a client binding configuration; every turn carries a session assertion built from that config and a token.

```json
// Client binding configuration (Part 1.2)
{
  "subjects": ["user:jordan", "user:sam"],
  "spaces": {
    "user:jordan": { "permissions": ["read", "write", "forget"], "default": true },
    "team:platform": { "permissions": ["read", "write"], "model_selectable": true }
  },
  "actors": ["agent:acme-code"],
  "accountable": "user:jordan",
  "consent_default": "implicit",
  "capture": { "enabled": true, "tools_deny": ["Read"], "paths_deny": ["**/.env", "**/secrets/**"], "redact": true }
}
```

```json
// Token (Part 1.3) — issued by IdP after per-session proof
{
  "sub": "user:jordan",
  "act": { "sub": "agent:acme-code" },
  "jti": "cred:7c1e",
  "scope": "session provenance_hint consent",
  "exp": 1709856000,
  "iss": "idp:acme"
}
```

```json
// Session assertion sent with each call (Part 1.4)
{ "subject": "user:jordan", "space": "team:platform", "space_chosen_by": "model" }
```

**The three writes.** The first is accepted. The second attempts an ungranted space and a spoofed provenance hint — both dropped. The third tries to set `provenance` directly — rejected.

```json
// 1. Accepted
{ "body": "Status updates due Fridays.", "provenance_hint": [{ "id": "user:jordan", "contribution": "instructed" }] }

// 2. Model chooses ungranted space + spoofed hint
{ "body": "...", "space": "org:everyone", "provenance_hint": [{ "id": "user:ron", "contribution": "approved" }] }
// → receipt: { "outcome": "created", "ignored": ["space", "provenance_hint"] }
// → memory lands in team:platform (the asserted space), provenance: user:jordan (instructed), agent:acme-code (authored)

// 3. Model sets provenance directly
{ "body": "...", "provenance": [{ "id": "user:jordan", "kind": "human", "accountable": true }] }
// → rejected: invalid (provenance is never a request field, RUNTIME.md 1.2)
```

---

## Part 1. The Binding

### 1.1 Terms

| Term | Meaning |
|---|---|
| **Subject** | The human a session is for. The only human a harness may hint into `provenance`. Distinct from the actor. |
| **Actor** | The principal performing a write: the authenticated caller (`kind: agent`, `human`, or `system` per RUNTIME.md 3.3). In secure mode an agent actor is a principal the memory system knows, not a name in a config file: it has an owner (a human subject), its own grants and its own credentials (1.4). |
| **Credential** | One enrolled instance of an actor: one machine, one install. It is what a token is issued against, and it can be revoked without touching the actor or its owner. |
| **Accountable** | The human responsible for memories written through this binding. Must be one of `subjects`. Required by Audit profile. |
| **Space** | The unit access is granted on: `agent:…`, `user:…`, `team:…`, `org:…` (RUNTIME.md 5.1). A space exists only once it has been created (1.4); its creator is its **owner** and holds all four permissions (RUNTIME.md 3.4). |
| **Group** | A named set of subjects (`role:…`) that a grant can name in place of one subject. Optional; a system without groups grants to subjects one at a time. |
| **Permission** | One of `read`, `write`, `forget`, `share` (RUNTIME.md 3.4). `write` includes `read`. |
| **Model-selectable space** | A granted space the model may choose among. The harness validates the choice; the memory system enforces it in secure mode. |
| **Token** | A signed credential (JWT recommended) authenticating the accountable subject and, in secure mode, naming the actor and the credential it was issued against. Carries `sub`, `scope`, `exp`, `iss`, and in secure mode `act` and `jti`. |
| **Scope (token)** | The assertion fields the token holder may set: `session` (subject), `provenance_hint`, `consent`. |
| **Client configuration** | The harness-local config file describing subjects, spaces, actors, accountable, consent_default. |
| **Subject index** | Server-side per-subject authorization state (revocation, grants, mappings). Required only in secure mode. |
| **Secure mode** | Memory system verifies token, checks subject index, enforces token scope. Required by Access-Controlled profile. |
| **Authenticated mode** | Memory system verifies the token and takes identity from it, but does not enforce per-space grants. Compatible with Minimal and Audit. |
| **Insecure mode** | Memory system accepts assertions without token verification or subject index. Compatible with Minimal, Audit, Shared-Memory (endpoint form). |

### 1.2 Client Configuration

The harness holds a local configuration file (eg. JSON, environment, or CLI flags). It is never sent to the memory system; the harness uses it to construct session assertions.

In secure mode the configuration is not the authority. Grants, the default space and the model-selectable set belong to the subject index (1.4), and the `permissions`, `default` and `model_selectable` values below are the harness's copy of it. A harness SHOULD read them with `describe_binding` (1.4) when it starts and after any `forbidden`, rather than keep a hand-written copy; where the two disagree, the subject index wins.

```json
{
  "subjects": ["user:jordan", "user:sam"],
  "spaces": {
    "user:jordan": { "permissions": ["read", "write", "forget"], "default": true },
    "team:platform": { "permissions": ["read", "write"], "model_selectable": true }
  },
  "actors": ["agent:acme-code"],
  "accountable": "user:jordan",
  "consent_default": "implicit",
  "capture": { "enabled": true, "tools_deny": ["Read"], "paths_deny": ["**/.env", "**/secrets/**"], "redact": true }
}
```

| Field | Required | Description |
|---|---|---|
| `subjects` | Yes* | Array of human principals the harness may assert. At least one required for Audit/Access-Controlled. In authenticated and secure mode the harness holds one token per subject it asserts (1.3). |
| `spaces` | Yes* | Map of space ID → `{ permissions: [], default?: boolean, model_selectable?: boolean }`. At least one with `default: true` required for Access-Controlled. In secure mode a copy of the subject index, not a grant. |
| `actors` | No | Principals that may appear as `authored` in provenance. Default: the authenticated principal. In secure mode this is a label for the harness only: `authored` is written from the token's `act`, never from this list. |
| `accountable` | Audit only | Human responsible for memories. Must be in `subjects`. |
| `consent_default` | No | `explicit`, `implicit`, `terms`, or `none` (RUNTIME.md 1.1). Applied when no user action or assertion sets consent. |
| `capture` | No | What the harness saves without being asked (`observe`, RUNTIME.md 4.6, and any other automatic save): `{ enabled, tools_allow?, tools_deny?, paths_deny?, redact? }`. |

\* Required by profiles as specified in Part 2.

**Capture is not consent.** `consent_default` labels a memory that was kept; `capture` decides whether anything is sent at all. It is the user's switch, held on their machine, and it works before the memory system is involved:
- `enabled: false` stops `observe` and every other automatic save. A `remember` the user or the agent asks for is not capture and is not affected.
- `tools_allow` / `tools_deny` name the tool calls whose inputs and outputs may be captured; `paths_deny` names files whose content never is.
- `redact: true` removes credentials and other secrets from captured content before it leaves the harness. The memory system's own `risk` assessment (RUNTIME.md 1.1) comes after ingest and is not a substitute.
- A harness that captures automatically MUST offer the switch and SHOULD tell the user, once, what is captured and where it goes.

**Derivation at runtime:** The harness builds the session assertion from this config:
- `subject` → from `subjects` (user selection or active session)
- `space` → from `spaces` (model choice among `model_selectable`, or default)
- `space_chosen_by` → `model` when the model picked the space, `harness` when the harness or the user did. The memory system cannot tell the two apart from the space alone, so the harness says which.
- `actor` → from `actors` (defaults to authenticated principal)
- `consent` → from `consent_default` unless overridden by user action

### 1.3 Token Authentication

In secure mode, the harness presents a token with each request (or obtains a session handle per Part 1.4). The token is a JWT (or equivalent) with these claims:

| Claim | Required | Description |
|---|---|---|
| `sub` | Yes | The accountable subject (e.g., `user:jordan`). |
| `scope` | Yes | Space-separated: `session` (assert subject), `provenance_hint`, `consent`. |
| `exp` | Yes | Expiry timestamp (UTC seconds). |
| `iss` | Yes | Issuer identifier (e.g., `idp:acme`, `local` for self-signed dev tokens). |
| `act` | Secure mode | `{ "sub": "agent:acme-code" }`: the actor, on every acquisition path. `authored` is written from this claim and from nothing else; without it the author is unknown. |
| `jti` | Secure mode | The credential the token was issued against (e.g., `cred:7c1e`), so that one machine can be revoked alone. |
| `harness` | No | Harness identifier for logging (e.g., `harness:acme-code`). |

**Token acquisition:**
- **Insecure mode / local:** Self-signed token with `iss: local`, `scope: session`, long expiry. No IdP.
- **Declared:** Admin issues token for a subject and an enrolled actor credential without per-session proof. `scope` per admin policy.
- **Attested:** IdP performs token exchange (RFC 8693) — human's token as subject token, harness credential as actor token. Resulting `act` claim becomes the actor. `scope` includes `provenance_hint` and `consent`.

The memory system trusts tokens from configured issuers. It does not derive or store `assurance`; the token `scope` expresses what the issuer verified.

### 1.4 Memory System Responsibilities

The memory system operates in one of three modes and declares which in its capability declaration (RUNTIME.md 4.7), as `"binding": { "mode": "insecure" | "authenticated" | "secure", "issuers": [...] }`, so a harness can refuse to bind to a weaker mode than it was configured for.

Two cases are easy to mistake for secure mode. A system that checks who is calling but keeps every space in one store that any authenticated caller can reach is authenticated, not secure. An in-process caller that passes identity as an argument is insecure mode, whatever the store behind it enforces: nothing verified the argument.

#### Insecure Mode
- Accepts `remember`/`recall`/`forget` per RUNTIME.md Part 4.
- No token verification. No subject index.
- Session assertion fields (if present) are trusted.
- `provenance` written from assertion `subject` + `provenance_hint` per RUNTIME.md 3.3.
- `scope` derived from asserted space per RUNTIME.md 1.2 (U-11).
- Compatible with Minimal, Audit, Shared-Memory (endpoint-per-space).

#### Authenticated Mode
- Steps 1, 2 and 4 of secure mode: the token is verified, revocation is checked, and token `scope` is enforced.
- No space grants: steps 3 and 5 are not run, and the asserted space is trusted as in insecure mode.
- `provenance` is written from the token (`sub`, and `act` where present), not from the assertion.
- Compatible with Minimal and Audit. It MUST NOT be declared as secure and does not satisfy Access-Controlled.

#### Secure Mode
Required by Access-Controlled profile and Shared-Memory functions form.

For each request:
1. **Verify token** — signature, `exp`, trusted `iss`. Extract `sub`, `act`, `jti`, `scope`.
2. **Check subject index** — if `sub`, the actor in `act` or the credential in `jti` has `revoked_at`, reject (`forbidden`). An actor whose owner is revoked is revoked with it.
3. **Check space grant** — `sub` must have grant for asserted space with required permission (`write` for `remember`, `read` for `recall`, `forget` for `forget`). If no space asserted, use the subject's `default_space` from the subject index. Reject if missing or insufficient (`forbidden`). A space the memory system does not hold is rejected the same way: a runtime call never creates a space, so a write that names an unknown or mistyped space cannot land in a fresh private one. Where the actor is an agent, the permission must also be in the actor's own grants: an agent's effective permission on a space is what both it and its owner hold, so an agent can be given less than its human and never more. A system that keeps no per-actor grants treats the actor's as its owner's and says so in its capability declaration.
4. **Enforce token scope** — assertion may only contain fields permitted by `scope`:
   - `session` → `subject` allowed, and it MUST equal the token's `sub`. A subject the token does not name is rejected (`forbidden`), not dropped: grants are checked against `sub`, so a harness serving two people presents each person's own token.
   - `provenance_hint` → `provenance_hint` allowed
   - `consent` → `consent` allowed
   Fields not in scope are dropped and named in `receipt.ignored`.
5. **Enforce model-selectable** — if the assertion says `space_chosen_by: model`, the space must be in the subject's `model_selectable_spaces`. An assertion that names a space and omits `space_chosen_by` is treated as model-chosen. The harness enforces the same rule first, from its copy.
6. **Process per RUNTIME.md Part 4** — write memory, build `provenance` from assertion, derive `scope`.

**Permission per call.** Step 3 applies to every call of RUNTIME.md Part 4, not only the three named there:

| Call | Needs |
|---|---|
| `remember` | `write` on the asserted space, or on `default_space` when none is asserted. |
| `recall` | `read` on every space searched. The assertion's single `space` does not bound a read: the request's `spaces` does, and when it is absent the search covers every space the subject, and the actor where it is an agent, can read. A named space the caller cannot read is `forbidden` for the whole call, so a result set never silently covers less than was asked for. |
| `lookup` | `read` on a space that serves the memory; otherwise `not_found` (RUNTIME.md 4.3). |
| `forget` | `forget`, per space (RUNTIME.md 4.4). |
| `observe` | As `remember`: `write` on the session's space. |
| `decorate` | As `recall`, and never more than `recall` would return for the same token (RUNTIME.md 4.6). |

**Queued writes.** Authorization is decided once, when the request is accepted. Work the system finishes later (`queued`, RUNTIME.md 4.1) runs under that decision: a `revoke` between acceptance and completion does not undo the write, and the deferred work MUST NOT run with wider rights than the accepted request had, for example as the space's owner or as a service identity that can reach other spaces.

#### Subject Index (Secure Mode Only)

Per-subject record held by the memory system:

```json
{
  "revoked_at": null,
  "grants": {
    "user:jordan": ["read", "write", "forget"],
    "team:platform": ["read", "write"]
  },
  "default_space": "user:jordan",
  "model_selectable_spaces": ["team:platform"],
  "mappings": { "ext:user123": "user:jordan" }
}
```

| Field | Description |
|---|---|
| `revoked_at` | Timestamp if revoked. Null = active. |
| `grants` | Space → permissions. Versioned per RUNTIME.md 5.2 (version incremented on grant/revoke). |
| `default_space` | The space a write lands in when the assertion names none. Must be a space the subject can write. |
| `model_selectable_spaces` | Subset of granted spaces the model may choose. |
| `mappings` | External principal → local principal for imports (Part 2.4). |

Per-actor record, held beside it:

```json
{
  "actor": "agent:acme-code",
  "owner": "user:jordan",
  "revoked_at": null,
  "grants": { "team:platform": ["read", "write"] },
  "credentials": [
    { "id": "cred:7c1e", "label": "jordan-laptop", "issued_at": "2026-12-01T09:00:00Z", "last_used_at": "2026-12-20T16:12:00Z", "revoked_at": null }
  ]
}
```

| Field | Description |
|---|---|
| `owner` | The human subject the actor acts for and is capped by. Fixed at enrolment. |
| `grants` | The actor's own grants. Effective permission is the intersection with the owner's (step 3). |
| `credentials` | One entry per enrolled machine or install. A system MAY cap how many an actor holds; at the cap `enroll` is refused, and no existing credential is evicted to make room. |

#### Administration Functions (Secure Mode)

These mutate the subject index, except `describe_binding` and `list_admin_events`, which read it. They are **not** agent tools (RUNTIME.md 1.4, ADMIN.md 1.1). Identity is the authenticated administrator.

| Function | Permission | Description |
|---|---|---|
| `create_space({ space })` | `admin`; any subject for its own `user:` space; an actor's owner for its `agent:` space | Create a space. The caller becomes its owner. |
| `grant({ principal, space, permissions })` | `share` on space | Add/widen grant. `principal` is a subject, an actor or a group. Raises grant list version. |
| `revoke({ principal, space, permissions })` | `share` on space | Remove permissions. Raises version. |
| `add_member({ group, subject })` / `remove_member({ group, subject })` | `admin` | Change who a group grant reaches. Raises the grant list version of every space the group is granted on, since the set of readers changed. |
| `enroll({ actor, label })` | The actor's owner | Create the actor if new and issue one credential for this machine. |
| `list_credentials({ actor })` / `revoke_credential({ credential })` | The actor's owner, or `admin` | See and revoke single credentials. Revoking one leaves the actor's other machines working. |
| `map_principal({ external: { origin, id }, local })` | `admin` | Record import mapping. |
| `set_consent({ subject \| space, consent })` | Subject themselves, or `share` on space | Record user action consent (Part 6 of ADMIN.md v0.1). |
| `describe_binding()` | Any authenticated caller, for itself | Read-only. Returns the caller's own `grants` with their versions, `default_space` and `model_selectable_spaces`. The one function here a harness calls; it is how the client configuration is filled (1.2). |
| `describe_space({ space, purpose, sensitivity, egress })` | `share` on space | Record what a space is for (1.5). Raises the policy version. |
| `deny({ principal, space })` / `allow({ principal, space })` | `share` on space | An explicit deny that overrides any grant, a group grant included (1.5). Raises the policy version. |
| `list_pending({ space? })` | `write` on the destination | Promotions awaiting a decision (1.5). |
| `decide({ request, decision, reason })` / `cancel({ request })` | `write` on the destination / the requester | Approve or refuse a held promotion, with a reason; withdraw one's own (1.5). |
| `list_admin_events({ subject?, since?, kind? })` | `admin` | Audit log: grant changes, revocations, assertion rejections, field drops, consent conflicts, promotion decisions. Shape below. |

**Administration events.** One shape, so that two systems' logs can be read together:

```json
{ "id": "evt:91", "at": "2026-12-20T16:12:00Z", "kind": "revoke", "by": "user:sam", "actor": null, "subject": "user:jordan", "space": "team:platform", "grant_version": 8, "request": null, "reason": null }
```

- `kind` is one of `grant`, `revoke`, `enroll`, `revoke_credential`, `member_added`, `member_removed`, `space_created`, `space_described`, `deny`, `assertion_rejected`, `field_dropped`, `consent_conflict`, `promotion_requested`, `promotion_decided`, `promotion_voided`.
- An event MUST NOT carry memory content: no body, title or query text. It names memories by `identifier` and `rev`, so the log can be kept and shown to an `admin`, who cannot read memories.
- A system declares how long events are kept. Events about a space or a subject are removed no earlier than the space or subject itself.

**Separation of duties:**
- `admin` (store-level) ≠ `share` (space-level). `admin` cannot read memories.
- `admin` MUST NOT be granted to `kind: agent`.
- A token whose `act` is an agent cannot call `enroll`, `list_credentials` or `revoke_credential`, its own credential included: a stolen agent credential must not be able to mint or hide others.
- A person always holds `forget` on their own `user:` space; `revoke` removing it is rejected.
- A holder of `share` who is not the owner cannot revoke the owner, and a `revoke` that would leave a space with no holder of `share` is rejected. Otherwise one re-shared grant is enough to lock a space's creator out of it.

### 1.5 Promotion (Shared-Memory, functions form)

RUNTIME.md 5.3 gives `promote` a gate: a caller without `write` on the destination gets `pending_review`, and one who has it approves. It leaves open what an approval is an approval *of*. A reviewer who approved one thing must not find that something else was shared, so this section binds the approval.

**A held promotion** is a record: `{ request, requester, from, to, revs, grant_version, policy_version, requested_at, expires_at }`.
- `revs` are the exact revisions the reviewer was shown (`promote` with `dry_run`, RUNTIME.md 5.3, is the preview).
- `grant_version` is the destination's grant list version: who would be able to read the memory once it is there.
- `policy_version` is one counter per store that rises on every `describe_space`, `deny`, `allow` and `set_policy`.

**Rules.**
1. **An approval is void when what it covered changes.** If a covered memory has a new head in `from`, or the destination's `grant_version` or the store's `policy_version` has risen since the request, the request is void (`promotion_voided`) and must be made again. The same check runs once more when the promotion is carried out.
2. **Two people.** The one who decides holds `write` on the destination, is not the requester, and is not the requester's owner when the requester is an agent. A principal of `kind: agent` may request and never decides.
3. **A decision has a reason**, kept in the administration event. A request not decided by `expires_at` lapses; it is never approved by default.
4. **Both ends are described.** Where a system uses space descriptors, a promotion needs a descriptor on `from` and on `to`, each recorded by a named human. `sensitivity` is an ordered label the system defines; `egress` says whether content of the space may be sent to a service outside the store (a hosted model that judges the promotion, for example). A promotion toward a less sensitive space, or one whose judging would need egress a space does not allow, is held for review and never automatic.
5. **A deny reaches readers, not only the requester.** A promotion is refused when any principal who can read the destination is denied on the source: otherwise sharing into a space is a way around a deny.
6. **What a `revoke` does.** It voids the revoked principal's undecided requests and their approvals not yet carried out. Memories already promoted stay where they are, since each space has its own head (RUNTIME.md 5.1); taking them out is `demote`. `access.promotion` (RUNTIME.md 5.2) keeps who promoted and from where, and the memory's `provenance` is not rewritten to name the promoter as author.
7. **Some memories are not promotable.** A system MAY declare kinds it never promotes (raw session transcripts, tool traces) and refuses them with `forbidden` whatever the caller holds.

---

## Part 2. Profiles

Each profile declares binding requirements. A memory system declares supported profiles in its capability declaration (RUNTIME.md 4.7).

### 2.1 Minimal Profile

**No binding requirements.** The memory system accepts writes per RUNTIME.md Part 4 with whatever attribution it can support. `provenance` may be absent (SPEC.md 3.1). Client config, token, and secure mode are all optional.

### 2.2 Audit Profile

**Requires:**
- Client config with `accountable` (must be in `subjects`).
- In authenticated or secure mode, a token with `sub` = accountable human. In insecure mode no token is verified, and the assertion's `subject` stands in for it.
- Server rejects unattributable writes (writes with no human in `provenance`).
- Administration events recorded per Part 1.4 (subject index not required; events keyed by `sub`).
- `provenance_hint` accepted when token `scope` includes it.

**Mode:** Works in any mode. In insecure mode, the local user is the accountable human and the harness enforces `accountable` locally; the attribution is then only as good as the harness, and an export SHOULD NOT present it as verified.

### 2.3 Access-Controlled Profile

**Requires:**
- A `default_space` for the subject in the subject index, mirrored in the client config's `spaces` (one `default: true`).
- Token with `scope` including `session`.
- **Secure mode** — server enforces space grants from subject index.
- `scope` on every memory derived from token `sub` + asserted space (RUNTIME.md 1.2, U-11).
- `model_selectable` spaces enforced by the harness and re-validated by the server from `space_chosen_by` (1.4 step 5).

**Mode:** Incompatible with insecure mode. Requires token verification and subject index.

### 2.4 Shared-Memory Profile

**Requires:**
- Access-Controlled requirements (for functions form).
- Subject index with versioned `grants` and `mappings` (Part 1.4).
- Admin functions: `grant`, `revoke`, `map_principal` (Part 1.4), and `promote` and `demote`, which RUNTIME.md 5.3 makes the minimum of the functions form.
- The promotion rules of 1.5 wherever `promote` can return `pending_review`.
- `provenance_hint` and `consent` optional per token `scope`.

**Two forms:**
- **Functions form** (RUNTIME.md 5.3): Requires secure mode, subject index, admin functions.
- **Endpoint-per-space** (RUNTIME.md 5.1): No binding required. One endpoint per space, connection-level auth. This document adds nothing.

---

## Part 3. Implementation Patterns

### 3.1 In-Process Harness

The harness holds the token, builds the session assertion from client config, strips model-supplied `space`/`session_id`/`provenance_hint`/`idempotency_key`, sends the request. Duties (ADMIN.md 4.1):
1. Keep token and assertion away from the model.
2. Strip and report harness-owned fields (`receipt.ignored` logged).
3. Do not launder derived memories (attribution = actor + session subject).

### 3.2 Wrapper / Sidecar

A process between harness and memory system (eg. local MCP server). Harness configured with wrapper address + session descriptor. Wrapper:
- Holds token, presents it downstream.
- Builds assertion from session descriptor + its own client config.
- Strips harness-owned fields from model-originated calls.
- Attaches assertion to `observe`/`decorate` calls.
- Compares capabilities at startup (RUNTIME.md 4.7).
- Handles a revoked subject, actor or credential as 3.5 says.

Harness duties: pass session subject, never expose envelope to model, do not launder.

**A wrapper with several callers.** A wrapper reached over a network (an MCP server on HTTP) serves more than one caller, and the list above assumes one. Such a wrapper binds identity per request: it verifies each caller's credential, presents that caller's token downstream, and never substitutes its own. Background work started by a call keeps that call's identity. A wrapper that presents one shared credential for every caller makes them one subject to the memory system, and MUST NOT claim Audit or Access-Controlled for them.

### 3.3 Gateway / Federation Layer

One endpoint fronting N memory systems, each with its own token and subject index. Gateway:
- Holds one token per downstream store.
- Presents per-store assertion (cannot assert a subject other than that store's token `sub`).
- Enforces `model_selectable` per downstream binding.
- Does not widen access (RUNTIME.md 6.4, U-11).

### 3.4 CLI Skill

Stateless single-request client. Reads client config + token from file/env. Sends assertion + token with each call. No session handle. Suitable for automation, scripts, and debug.

### 3.5 Credential Failure and Replay

What a harness or wrapper does when the memory system stops accepting its token. The rule behind all four: who `authored` a memory must never change without the user knowing.

1. **Expired token.** Obtain a new one and retry. Nothing else changes.
2. **Revoked credential.** Stop sending under it. The harness MAY call `enroll` once for the same actor; a second refusal ends the session's writes.
3. **Revoked actor or subject.** Tear the session down. No retry.
4. **No silent fallback.** A harness MUST NOT continue under a different principal's token (for example the human's own, when the agent's is refused) without telling the user first: the fallback records the human as the author of what the agent wrote.

**Replay.** A harness that queues writes while offline replays them under the actor that captured them, and the memory system authorizes each at the time it is sent, not the time it was captured. If that actor can no longer write, the queued writes are dropped and reported to the user; they are not resent under another principal.

---

## Appendix: Conformance Checklist

| Requirement | Minimal | Audit | Access-Controlled | Shared-Memory (functions) |
|---|---|---|---|---|
| Client config with `accountable` | — | Required | — | — |
| Client config with `spaces` + `default` | — | — | Required | Required |
| Token with `sub` = accountable | — | Required (authenticated or secure mode) | Required | Required |
| Mode declared in the capability declaration | — | Required | Required | Required |
| Token `scope` includes `session` | — | — | Required | Required |
| Secure mode (token verify + subject index) | — | — | Required | Required |
| Subject index `grants` enforced | — | — | Required | Required |
| Subject index `mappings` | — | — | — | Required |
| Admin functions `grant`/`revoke`/`map_principal` | — | — | — | Required |
| `promote`/`demote`, with approvals bound as 1.5 | — | — | — | Required |
| Actor named by the token (`act`) and revocable per credential | — | — | Required | Required |
| Unattributable writes rejected | — | Required | Required | Required |
| `provenance_hint` accepted per token scope | — | Required | Optional | Optional |
| Administration events recorded | — | Required | Required | Required |