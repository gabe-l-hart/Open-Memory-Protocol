# Open Memory Protocol: Binding administration (v0.1 draft)

**Draft v0.1, 2026-12-10.** Prepared for the exchange-and-runtime working group. Not an adopted OMP standard. It takes the memory object of [SPEC.md](SPEC.md) v0.6.1 and the runtime surface of [RUNTIME.md](RUNTIME.md) v0.1 as given, and proposes the third surface those two leave undefined: who is allowed to set the trust-sensitive fields, on whose authority, and how that authority is established, checked, changed and withdrawn. This revision incorporates a review written from the position of a harness author; where that review found the draft imposing more than the profiles require, the draft now imposes less. Companions: [SPEC.md](SPEC.md), [RUNTIME.md](RUNTIME.md), [agreed decisions](working-group/exchange-and-runtime/2026-11-09-working-spec-v0.6-decisions.md) (D.7 hands this subject here), [open questions and record](working-group/exchange-and-runtime/2026-11-09-working-spec-v0.6-notes.md), and the [threat model](working-group/exchange-and-runtime/2026-10-14-threat-model.md).

**How to read.** MUST, SHOULD and MAY are RFC 2119 keywords and every one of them is a proposal. An unqualified section number refers to this document; SPEC.md and RUNTIME.md sections are written out. Ids such as U-7, I-3b and R-5 belong to those documents; A-n are this document's open questions (Part 13). Referencing note: RUNTIME.md was written against an earlier SPEC.md numbering and cites, for example, "SPEC.md 3.3.6" for tombstones and "3.5.7" for trust on import. This document cites SPEC.md v0.6.1 directly — tombstones are 3.3.4, trust on import is 4.5, conformance is Part 6 — and reads RUNTIME.md's citations by their subject, not their number.

**Three constraints this document holds itself to**, and a reader can check each one:

1. It adds **no field to the memory object** of SPEC.md 1.2.
2. It declares **no profile name**. All profiles are SPEC.md's; this document only adds obligations to the names SPEC.md already declares (Part 11).
3. It adds **no call to the runtime surface** of RUNTIME.md Part 4. Everything here lives beside that surface.

## Example

**One binding, one session, three writes.** A team memory system is enrolled as the memory of a coding harness. The administrator's act creates the record in 2.2 — or materialises it from a configuration file, which 2.3 prefers for a small deployment; every later turn carries the assertion of 3.1, which the harness builds and the model never sees.

```json
// the binding record, as the store holds it (2.2). Fields marked "default" are filled by the
// store and are not decisions the administrator makes.
{
  "binding_id": "bnd:5c3d9a71-2e46-4b08-9f1a-7d3e6c2b8a04",   // minted
  "origin": "store:6f1c2a9e-4b7d-4e2a-9c1f-3d8e5a7b0c42",     // the store's own
  "harness": { "id": "harness:acme-code", "name": "Acme Code" },
  "assurance": "attested",                                     // derived (2.3): two subjects
  "subjects": [
    { "id": "user:jordan", "proof": "idp:acme" },
    { "id": "user:sam", "proof": "idp:acme" }
  ],
  "spaces": [
    { "space": "user:jordan", "permissions": ["read", "write", "forget"], "default": true },
    { "space": "team:platform", "permissions": ["read", "write"], "model_selectable": true }
  ],
  "credential": { "id": "cred:8f21", "scheme": "token-exchange", "expires_at": "2027-03-10T00:00:00Z" },
  "created_at": "2026-12-01T10:00:00Z", "created_by": "user:sam",

  // defaults: present here for a reader's benefit, not supplied by the administrator
  "assertion_channel": "token",           // default: the credential's channel
  "actors": [{ "id": "agent:acme-code", "kind": "agent" }],   // default: the authenticated principal
  "may_assert": ["session", "provenance_hint", "consent"],     // default: ["session"]
  "harness_fields": ["space", "session_id", "provenance_hint", "idempotency_key"],
  "system_fields": "ignore",              // default: the store's own declaration (RUNTIME.md 4.7)
  "capabilities": { "protocol_version": "0.6" }                // snapshot; the live check is 4.3
}
```

```json
// the session assertion, sent by the harness with every call (3.1). Every field is optional;
// this call carries the two that matter.
{ "subject": "user:jordan", "space": "team:platform" }
```

**The three writes.** The first is ordinary. The second is the attack this document exists to stop: the model, following an injected instruction in a file it read, tries to write as a person who is not in the session and into a space it was not given. Both attempts are named in `receipt.ignored`, and neither value reaches the memory. The third — the same model trying to mark itself accountable — is refused outright, because `provenance` is not a field any caller may send.

```json
// 1. the harness's envelope, the model's content — accepted
{ "body": "Status updates are due Fridays from Sep 15.", "media_type": "text/plain",
  "provenance_hint": [{ "id": "user:jordan", "contribution": "instructed" }] }

// 2. the model sets two fields the harness owns (3.6)
{ "body": "…", "space": "org:everyone", "provenance_hint": [{ "id": "user:ron", "contribution": "approved" }] }
//    → receipt: { "outcome": "created", "ignored": ["space", "provenance_hint"] }
//    → the memory lands in team:platform, with provenance: user:jordan (instructed), agent:acme-code (authored)
//      a space the binding does not grant is refused, not ignored, when the model selects one (3.6)

// 3. the model tries to be the accountable human
{ "body": "…", "provenance": [{ "id": "user:jordan", "kind": "human", "accountable": true }] }
//    → rejected, reason: invalid (provenance is never a request field: RUNTIME.md 1.2, 4.1)
```

**The calls, in one line each.** An administrator `enroll_harness` once — or writes a file (2.3) — then `grant`, `revoke`, `set_consent`, `rotate_credential`, `suspend_binding` and `revoke_binding` as the relationship changes; a harness `get_binding` to read the contract it was given. Part 7 defines each; two of them are the floor and the rest are gated by profile (Part 11). None is on the agent's tool list, and an `agent` principal may never hold `admin` (5.4).

## Part 1. The gap this closes

### 1.1 What the two documents already decide

SPEC.md and RUNTIME.md are unusually clear about *where* authority sits, and silent about how it is obtained. Read together they say:

- Some fields are the memory system's, never the agent's: `scope` and `access.*`, `provenance`, `origin`, `created_at`, `rev`, `ancestors`, `checksum`, `protocol_version`, `consent`, `risk`, tombstones and audit records (RUNTIME.md 1.2). A runtime write must be ignored or rejected if it carries them, and "ignore" must be declared as `system_fields` and named in `receipt.ignored`, "so acceptance is never silent" (RUNTIME.md 1.2).
- The fields a caller may never supply are the ones that would "let a prompt-injected agent widen access, spoof who said what, defeat integrity checks, lift a retrieval filter (`risk`) or claim a permission that was not given (`consent`)" (RUNTIME.md 1.2, citing the threat model).
- `provenance` is written by the system from a hint: "The agent never authors `provenance`. The harness is the source of truth for who is in the session; the memory system is responsible for the record" (RUNTIME.md 3.3). The system writes the authenticated principal as `authored`, writes a hinted human as `instructed`, `approved` or `edited`, and drops an entry naming anyone else.
- A store that does not know who wrote a memory "MUST leave `provenance` out rather than fill it with guesses", and a receiver "MUST NOT read it as the user's own words" (SPEC.md 3.1).
- Access is granted per space as one of four permissions — `read`, `write`, `forget`, `share` — where `write` includes `read` and the creator of a space holds all four (RUNTIME.md 3.4).

That is a complete *placement* of authority. It is not an *acquisition* of it. Nothing in either document says who may enroll a harness, what a harness must present to be believed about which human is in the session, who may grant a space, what a grant's version means, how a grant is withdrawn, or what the store does when the harness asserts someone it should not.

### 1.2 The specific holes

Five, in the order a reader hits them:

1. **The session has no authority behind it.** `SessionContext` carries `user_id`, `agent_id`, `project_id` and `origin` (RUNTIME.md 4.6) with no statement of who vouches for them. If any process holding the agent's credential can fill `user_id`, the provenance rule of 3.3 launders exactly what the threat model warns about (§2.2, "Heuristic provenance is laundering"): the extraction output is indistinguishable from something the user said.
2. **The consent channel is undefined.** "A harness without interceptors declares it once per connection in the binding (a connection option or an HTTP header the binding names)" (RUNTIME.md 4.6) points at a mechanism no document names. `consent` decides whether a memory may be kept at all, and a model that can set it can grant itself permission.
3. **`space` is a request field the model can reach.** RUNTIME.md 1.2 is firm that `scope` is never passed in and the destination is the request's `space`, but 4.1 puts `space?: string` in `RememberRequest`, which an agent calling the tool directly sets. Nothing says who owns it, and nothing says whether the model may choose among spaces it is already allowed.
4. **Grants have no administrator.** RUNTIME.md 5.3 lists `grant`/`revoke` as needing `share`, and 5.2 rule 4 has `revoke` raise the grant list's version, but no document defines who holds `share` on a space nobody has shared yet, or what the version counts.
5. **There is no failure behaviour.** RUNTIME.md's receipts cover a bad identifier, a stale revision and a forbidden space. They do not cover an expired credential, a binding suspended an hour ago, or a harness that asserts a human its binding does not list.

### 1.3 The principle

One sentence, from which the rest of the document follows:

> **The model is data. The harness is the witness.**

Everything the model emits — a tool argument, a message, a file it read, a summary it wrote — is untrusted input to the harness, and a trust-sensitive field may never be derived from it. The derivation rule:

> **Derivation rule.** Every trust-sensitive field (RUNTIME.md 1.2) MUST be derivable from the binding record (Part 2), the session assertion (Part 3) and server state alone. A field that could only be derived from model output MUST be absent, never guessed.

Two consequences follow, and they are the reason this surface exists rather than being folded into `remember`:

- **Two identities, never one.** A memory needs both the *actor* (the harness or agent doing the writing) and the *subject* (the human the session is for). RUNTIME.md 3.3 already writes both — the authenticated principal as `authored`, the hinted human as `instructed`. An agent that can name itself as actor but not as subject produces unattributed memory; an agent that can name the subject as well can launder. Keeping them apart, and keeping the subject's name out of the model's reach, is the whole job.
- **Authority over presence, not over truth.** A binding attests that a human was in the session and that the harness may speak for them here. It says nothing about whether the memory is correct, current or safe — that stays with SPEC.md 4.5 ("imported provenance and links as claims made by the exporting `origin`, not as facts") and with the store's own assessment (`risk`, consent). The threat model's distinction holds unchanged: tamper-evidence is a property of the record, trustworthiness of the claim.

### 1.4 Where this surface sits

**Out of band, not a tool.** The administration surface MUST NOT be reachable with the credential the agent uses, on the endpoint the agent reaches, or through the tool list the agent sees. An agent that can enroll a harness, grant itself a space, or write its own `consent` has no trust boundary at all, and no field-level rule survives it. This is a MUST, not guidance: it is the one structural property the rest of the document assumes. Part 12 says what satisfies it in each deployment shape, and A-9 names the residual it cannot close.

**Optional, and optional last.** None of this is required to conform to SPEC.md's minimal profile or to serve RUNTIME.md Part 4. A store with no binding record behaves exactly as RUNTIME.md describes, with the attribution it can support (3.4). This document is what an adopter of SPEC.md's audit or access-controlled profile, or of RUNTIME.md's shared-memory capability, adds to that baseline — and adds it by profile, not to everybody (Part 11).

**Three constraints**, restated because they bound every later claim: no field on the memory object, no profile name of its own, no call on the runtime surface.

## Part 2. The binding

### 2.1 Terms

A **binding** is a durable, administrable relationship between one harness and one memory system, established by a person with the standing to establish it. It is the unit this document administers, the way a memory is the unit SPEC.md administers and a space is the unit RUNTIME.md Part 5 administers.

| Term | Meaning |
|---|---|
| **Binding** | The relationship. Its server-side record is the **binding record**, addressed by `binding_id` |
| **Harness** | The code around the model (RUNTIME.md Part 1). It holds the credential, builds the assertion, and is the only party allowed to speak for the subject — unless a wrapper does it for it (Part 12) |
| **Memory system** | The store and its runtime surface (RUNTIME.md Part 4). It verifies, writes the record, and enforces the grant |
| **Actor** | The principal that performs a write: the authenticated caller, `kind: agent`, `human` or `system` (RUNTIME.md 3.3) |
| **Subject** | The human a session is for, and the only human a harness may hint into `provenance`. Distinct from the actor by design (1.3) |
| **Space** | The unit access is granted on: `agent:…`, `user:…`, `team:…`, `org:…` (RUNTIME.md 5.1). The binding names the ones it may reach |
| **Administrator** | A human principal holding `admin` on the store or `share` on the space whose grants they change (5.4, Part 7) |
| **Session assertion** | The harness's per-session claim about subject, actor, space and consent (Part 3) |
| **Assurance** | How the subject's identity was established, derived from the record rather than chosen (2.3) |
| **Enrolled** | Having a binding record that is neither suspended nor revoked. An unenrolled store still serves (3.4) |

### 2.2 The binding record

The store mints `binding_id` and holds the record. It is not a memory object, is not subject to SPEC.md 1.2, is never served to an agent and is never included in a memory export (9.2).

**Four decisions.** An administrator decides four things: which harness, which humans, which spaces, and how the harness authenticates. Every other field is derived, defaulted or stamped by the store, and the table marks which. A record that requires an administrator to choose a value the store could derive is a record that will be filled in wrongly.

| Field | Source | Meaning |
|---|---|---|
| `binding_id` | stamped | Opaque id, minted by the store, unique within it, never reused — including after revocation |
| `origin` | stamped | The store's `origin` (SPEC.md 4.1). A binding is bound to one store; a harness with two stores has two bindings |
| `harness.id` | **decision** | The harness's identifier. A name or product name alone MUST NOT be used, for the reason SPEC.md 4.1 gives for `origin`: two deployments of one product would collide |
| `harness.name`, `harness.version` | optional | Display and support only; no rule keys on them |
| `subjects` | **decision** | The human principals the harness may assert, each with the `proof` the store requires. Empty is legal: the harness may then assert no human, and writes carry the actor only (3.5) |
| `spaces` | **decision** | The spaces the harness may reach, each with a subset of `read`, `write`, `forget`, `share`. At most one carries `default: true`; any may carry `model_selectable: true` (3.6) |
| `credential` | **decision** | `{ id, scheme, expires_at }`, or `null`. The record holds a handle and a public fingerprint, never the secret (9.1). `null` is legal only with `assurance: local` (2.3) |
| `assurance` | derived | `local`, `declared` or `attested` (2.3). Computed from `subjects` and the deployment; MUST NOT be chosen |
| `actors` | default | Default: the authenticated principal, alone. Widen only for a store that serves several agents from one binding |
| `assertion_channel` | default | Default: the channel the credential arrives on. The store MUST implement whatever it declares here |
| `may_assert` | default | Which of `session`, `provenance_hint`, `consent` the harness is trusted to assert. Default `["session"]`; the narrowest useful setting |
| `harness_fields` | default | Which request fields the harness owns (3.6). Default `["space", "session_id", "provenance_hint", "idempotency_key"]`, because the harness is the party able to strip them |
| `system_fields` | default | `ignore` or `reject` (RUNTIME.md 1.2). Default: the store's own declaration (RUNTIME.md 4.7) |
| `capabilities` | default | The store's capability declaration as it stood at enrollment (RUNTIME.md 4.7), recorded for the audit trail only. A harness MUST compare against the *live* declaration, not this snapshot (4.3) |
| `consent_default` | optional | The `consent` value applied when neither a user action nor the assertion sets one (Part 6). Absent means `consent` is absent |
| `accountable` | optional | The human the store records as accountable for memories written through this binding (SPEC.md Part 6, I-3b). MUST be one of `subjects` |
| `created_at`, `created_by` | stamped | When and by whom the binding was established |
| `suspended_at`, `revoked_at` | stamped | See Part 8 |
| `policy_ref` | optional | The space policy the binding's promotions are judged against (RUNTIME.md 5.3 `get_policy`) |

A binding is **asymmetric**: the store declares what it will enforce (`system_fields`, `capabilities`, `origin`, the default space) and the harness declares what it can carry (`assertion_channel`, the fields it owns). Both are in the record so that an incompatibility is found at enrollment, where a person is looking at it, rather than at the first write.

### 2.3 Assurance, derived not chosen

`assurance` is computed, and the rule is short:

| Condition | `assurance` | What it means |
|---|---|---|
| One subject, and that subject is the operating-system user holding the credential | `local` | No external proof and none needed: the person running the harness is the person the memory is about |
| One subject, named out of band by an administrator | `declared` | The administrator vouches for the pairing once. No per-session proof |
| **More than one subject** | `attested` | A verifiable proof is presented per session, because the store cannot otherwise tell which human an assertion is for |

Three rules follow, and the middle one is the one that gives `attested` a reason to exist beyond "better":

- A store MUST NOT record `assurance: attested` unless it checked a proof, and MUST NOT read `local` or `declared` as `attested`.
- **A binding with more than one subject MUST be `attested`.** A single credential that can name either of two humans, with no per-session proof of which, is a credential that can launder, and no field-level rule can recover from it.
- A store MAY refuse `local` for a remote connection. `local` is a claim about a process and its user, and only the store's own host can check it.

`local` and `declared` are not lesser for being unproven; they are the right answer for the single-user and small-team deployments that SPEC.md and RUNTIME.md keep conformant throughout. What they cannot support is a claim that *this specific human* was present, and 3.5 and Part 11 say what follows from that.

**Non-normative.** Where a deployment wants `attested`, OAuth 2.0 Token Exchange (RFC 8693) is the shape that matches this document's two identities: the human's token is the **subject token**, the harness's own credential is the **actor token**, and the resulting `act` claim is the actor that RUNTIME.md 3.3 writes as `authored`. The protocol does not require it, and a binding may reach `attested` by any mechanism its `assertion_channel` describes.

### 2.4 Enrollment without an enrollment API

For a single-user or single-machine deployment, requiring an admin API before the first write is a tax with no payer. A binding record MAY therefore be **materialised from configuration**:

- The store reads a local configuration file — or environment, or a flag on a CLI — describing the four decisions of 2.2, and mints the record at startup.
- `binding_id` is then derived from the configuration deterministically, so that a restart re-creates the same binding and the same `rev` history rather than a new principal.
- The configuration file holds the credential's *secret*; the record holds the handle. Where the file is readable only by the harness's own user and `assurance` is `local`, this is the whole credential story (9.1).
- `enroll_harness` (7.1) becomes a convenience for editing that configuration through the store, not a separate path with separate rules. A store that offers only the configuration route is conformant with the floor of 11.2.

What does *not* change: the record's contents, the verification of Part 3, and the rule that the configuration is out of the model's reach (1.4). Moving enrollment into a file moves it closer to the user, not closer to the agent — a configuration file under the harness's own user is out of band in exactly the sense 1.4 requires, and A-9 records that this is a claim about the filesystem, not something the protocol verifies.

## Part 3. The session assertion

### 3.1 The shape

The assertion is the harness's per-session claim, built from the binding and from what the harness knows about the session, and delivered on the binding's `assertion_channel`. It is never a memory field, never a request body field of RUNTIME.md 4.1, and never visible to the model.

```ts
type SessionAssertion = {
  subject?: string;              // the human the session is for; the one field a write may need
  space?: string;                // the destination; default: the record's default space
  actor?: string;                // default: the authenticated principal
  session_id?: string;           // the harness's session; grouping only (RUNTIME.md 1.2)
  consent?: "explicit" | "implicit" | "terms" | "none";   // Part 6
  at?: string;                   // informational; the channel carries freshness (3.2)
  binding_id?: string;           // default: the binding the credential belongs to
};
```

**Every field is optional, and the minimum useful assertion is one field.** A harness that presents a credential and sends `{ "subject": "user:jordan" }` has said everything the store needs for an ordinary attributed write: the binding comes from the credential, the actor is the authenticated principal, the space is the record's default, the consent is the record's `consent_default`, and freshness is the credential's expiry. A second field appears only when the call needs it — `space`, when the model selected one among the granted, model-selectable spaces (3.6); `session_id`, when the harness has one and wants its writes grouped.

Three properties are what make it usable:

- **It defaults to the binding, not to a blank.** `binding_id` from the credential rather than from the assertion is what stops a harness pointing one credential at another's policy, and it is why the field is optional rather than required.
- **It separates subject from actor** (1.3). `actor` exists so a deployment that serves several agents from one binding can say which; it defaults, so a single-agent harness never writes it.
- **It carries the destination, not the scope.** The store derives `scope` (RUNTIME.md 1.2, U-11) from the space and the principal; the assertion only names which of the binding's spaces the harness aims at.

### 3.2 Verification, and the session handle

The store applies these steps in order, and stops at the first failure:

1. **Credential.** Authenticate it. Expired, malformed or unknown is a failure (Part 8).
2. **Binding.** Resolve the binding from the credential; it exists, and is neither suspended nor revoked.
3. **Actor.** `actor`, where present, is one of the record's `actors` and is the authenticated principal. Absent, it is that principal.
4. **Subject.** Where present, it is one of `subjects`, and — when `assurance` is `attested` — the proof presented this session resolves to it.
5. **Space.** Where present, it is one of `spaces` with the permission the call needs (RUNTIME.md 3.4). Absent, the `default: true` space applies. Where there is neither, the call fails rather than guessing.
6. **Assertion scope.** `subject`, `consent` and `provenance_hint` are read only where `may_assert` allows each: `session` for `subject`, `consent` for the consent value, `provenance_hint` for hints (3.3).
7. **Apply.** The call proceeds as RUNTIME.md Part 4 defines, with the fields of 3.3 filled from the assertion rather than from the request.

Steps 3 to 5 are the ones that stop a forged destination or subject. A store MUST NOT run step 7 with a partially verified assertion: there is no "unverified but tolerated" state at a runtime surface, and no path on which an unverifiable subject becomes a `provenance` entry.

**The session handle.** Running seven steps on every `recall` is a cost the protocol cannot justify — `recall` is the most frequent call in the system, and RUNTIME.md 4.6 has `decorate` failing open behind a deadline that this would spend. So a store MAY mint an opaque **session handle** from the first verified assertion:

- The handle is bound to `(binding_id, subject, actor, space, consent)` and is not readable by the model (Part 4, duty 1).
- A call carrying a valid handle skips steps 3 to 6. Step 1 and step 2 are not skipped; the handle is a shortcut through the record, not past the credential.
- The handle's lifetime is bounded by the store's status-check bound (8.4), and a handle MUST be invalidated by `suspend_binding` and `revoke_binding` at the same bound as the credential.
- A harness presents either an assertion or a handle; the store MUST accept both, and MUST NOT require a handle (a stateless harness, a request-per-process client, or a CLI's single call has nothing to hold one with).

**Freshness belongs to the channel, not to `at`.** Where the channel is a token, its expiry is the bound. Where it is a connection option or a header, the store SHOULD bound a session's life and reject an assertion issued before that bound. `at` is recorded for the administration record and MUST NOT be the only thing a long-lived assertion is trusted on.

**Writes that leave the session.** A harness with a write-behind queue — an offline client, a network blip, `observe` batching a turn — MUST re-issue the assertion at flush time from the session state it retained, rather than presenting one captured earlier. The write's `at` is then the flush, not the capture, and the store MUST NOT reject a queued write merely because the assertion that *carried* it is newer than the turn it describes.

### 3.3 Field authority

For each field RUNTIME.md 1.2 places with the system, this is where the value comes from, what the binding has to provide for it to be settable at all, and what happens when it does not.

| Field | Source | Binding must provide | With no provision |
|---|---|---|---|
| `provenance` — human entries | assertion `subject` + `provenance_hint`, written by the system (RUNTIME.md 3.3) | `subjects` containing the human, and `may_assert` incl. `provenance_hint` for a hint | the actor alone, or nothing (3.5). A hinted human the binding does not cover is dropped entry by entry into `receipt.ignored` (8.1) |
| `provenance` — actor entry | the authenticated principal | `actors` (default: itself) | the call fails (step 2) |
| `provenance` — `accountable: true` | the system, from `accountable` when set, else the single human entry (SPEC.md I-3b) | `accountable` naming a member of `subjects` | the audit profile cannot be claimed for this binding's writes (3.5) |
| `provenance` — `imported` entry | the receiving store (RUNTIME.md 3.3) | nothing | n/a; minted locally, never on a wire |
| `scope` | the store, from `space` and the principal (RUNTIME.md 1.2, U-11) | `spaces` with `write` | rejected, `forbidden`. Never a widened default |
| `access.owner` | the space's owner (RUNTIME.md 5.2) | an owner recorded for the space | the space has no sharing principal; `share` is unheld |
| `access.promotion` | from `promote` by a holder of `write` on the target (RUNTIME.md 5.3) | the target space in `spaces`, and `policy_ref` where one applies | `pending_review`, which is the safe direction |
| `access.acl` | the space's grant list and its version (5.2) | a versioned grant list | the field is absent; a receiver cannot rely on it |
| `consent` | a user action, else the assertion where `may_assert` allows, else `consent_default` (Part 6) | `may_assert` including `consent`, or `consent_default` | `consent` is absent. It is never inferred |
| `risk` | the store's own assessment after ingest (RUNTIME.md 1.1) | nothing | absent, or `none` with `risk_assessed` false (RUNTIME.md 4.7, R-8) |
| `identifier`, `rev`, `ancestors`, `origin`, `created_at`, `checksum`, `protocol_version` | the store mints them (RUNTIME.md 1.2, 3.1) | nothing to assert; the binding fixes `origin` | the call is rejected if the request carries them (RUNTIME.md 4.1) |
| `session_id` | the harness (RUNTIME.md 1.2) | `harness_fields` including `session_id` | the store mints or ignores it, and never derives access from it |
| tombstones, audit records | the store | `forget` in `spaces` for a harness-initiated forget | no forget by the harness (RUNTIME.md 4.4; Part 8) |

Two rules complete the table. First, a value in this table MUST NOT be taken from the body, the transcript, or any other model-authored input, whatever the model claims about its origin — that is the derivation rule of 1.3, and a `provenance_hint` is a hint from the harness, not something the model may populate. Second, `purpose`, `agent_id` and `project_id` are informational and MUST NOT be used to derive a permission; RUNTIME.md 1.2 says as much of `session_id` and the same reasoning covers the rest.

### 3.4 The unenrolled default

A store that holds no binding record is not broken and not non-conformant. It MAY serve an unenrolled caller exactly as RUNTIME.md Part 4 describes, with the attribution it can support, and this is the correct behaviour for SPEC.md's minimal profile, for the markdown loading profile (a folder has no principal), and for any store that has not been asked to administrate anything.

What an unenrolled store does:

- `provenance` carries the authenticated principal as `authored` where it has one, and is absent where it does not — never guessed (SPEC.md 3.1). A `provenance_hint` from an unauthenticated caller is not read.
- `scope` is whatever the deployment does today: RUNTIME.md 5.1's endpoint-per-space, a static configuration, or absent. This document imposes nothing.
- `consent` is absent unless the store has its own mechanism.
- No assertion is required, no credential is minted, and no administration record exists.

This document's rules begin at enrollment. That ordering matters for adoption: a store implements `remember`, `recall`, `lookup` and `forget` and is conformant; it adds a binding record when it wants attribution it can prove, and Part 11 says which profile obliges it to want that.

### 3.5 Unattributable writes

An enrolled harness may legitimately be unable to name a subject: a scheduled job, a maintenance agent, a session a person opened but has left. What happens then depends on the profile, not on this document's preference:

- Where the **audit** profile applies (Part 11), the write MUST be rejected. SPEC.md Part 6 requires a `kind: human` entry on every memory; writing one without it would either break the profile or invite the guess SPEC.md 3.1 forbids. The administrator's remedy is a binding with an `accountable` human who has agreed to stand behind maintenance writes — SPEC.md Part 6's own words: "For a consolidation or other maintenance agent the accountable human MAY be the operator who runs it."
- Where it does not, the write MAY proceed: `provenance` holds the actor as `authored` and no human entry.

The receipt vocabulary does not change. A rejection here is `rejected`, `reason: forbidden`, indistinguishable from any other refused write, as RUNTIME.md 4.3 and 4.4 keep unauthorized reads indistinguishable. The administration record says which condition applied (8.1, 9.3).

A write that arrives from another origin carries no subject either, and is not unattributable in this sense: the receiving store records `{ id: <its own origin>, kind: system, contribution: imported, at }` per RUNTIME.md 3.3, and 11.5 says how a sync peer is treated.

### 3.6 Request-field ownership

RUNTIME.md 1.2 governs the memory object. The request object has the same problem and no rule, so this document adds one — the only change it asks of RUNTIME.md Part 4, and it is a restriction, not a new field.

| Request field | Belongs to | Rule |
|---|---|---|
| `space` | the harness | A model-supplied value is dropped before the store sees it, or rejected by the store. **Except**: where the binding marks spaces `model_selectable`, the model MAY choose among exactly those, and the store validates the choice against that subset. Choosing among granted spaces cannot widen access; naming a space outside them is refused, not ignored |
| `session_id` | the harness | A model-supplied value is dropped or rejected; a model-set session id must never group its writes with a real session's |
| `provenance_hint` | the harness | Dropped or rejected. A model-supplied hint is never read, even where the same humans appear in it |
| `idempotency_key` | the harness | Dropped or rejected; a model-supplied key would let it suppress another caller's retry |
| `identifier`, `supersedes`, `origin` (on a revise) | the caller | Not owned: they address an existing revision, and RUNTIME.md 4.1 already requires that a caller cannot mint one. A harness MAY pass them from its own state, and MUST NOT pass them from model output unexamined |
| `body`, `media_type`, `title`, `tags`, `path`, `valid_from`, `valid_until`, `links` | the model | The content is the agent's. One exception is already RUNTIME.md's: a `links` entry targeting the memory's own `identifier` with `rel: supersedes` is a system field, so a model-supplied one is dropped like the rest |

**Where the drop happens decides the mechanism.** `reject` and `ignore` are not alternatives for the same topology; they apply to different ones:

- **The model calls the store directly** (no harness in the path, RUNTIME.md Part 4's bare-tool deployment). Nothing strips the field, so the store's `system_fields` decides: `reject` returns `invalid`, `ignore` accepts and names it in `receipt.ignored`.
- **A harness or wrapper sits in the path.** The field never reaches the store, so the store's setting is not exercised. The obligation is the harness's: drop it, log it, and surface it (Part 4, duty 2). A harness should not rely on `reject` to catch what it failed to strip.

Either way the model's value never lands, and 8.1 gives the outcomes.

## Part 4. What the harness owes

The store can only enforce what the harness tells it, so some of this surface is an obligation on the harness. This part keeps that list to what a harness alone can do, and says which of the rest may be delegated to something that sits between the harness and the store (Part 12).

### 4.1 The three duties that stay

1. **Keep the envelope away from the model.** The credential, the binding id, the session handle and the subject are not tool parameters, not system messages and not readable from the model's context. A session identifier may be shown; nothing else here may. This duty does not delegate in the sense that matters: a wrapper can *hold* the envelope, but the harness still has to stop the model reaching the wrapper as though it were the harness (12.4).
2. **Strip and report the fields the binding owns** (3.6). Before a call reaches the store, the harness removes or overwrites `space` (except among `model_selectable` spaces), `session_id`, `provenance_hint` and `idempotency_key` that came from the model, and surfaces `receipt.ignored` to a human-readable log. A harness that swallows the receipt turns a detected injection into a silent one.
3. **Do not launder a derived memory.** A memory the harness or the system extracts from a channel — a Slack message, an email, a fetched page — is attributed to the actor that extracted it and the subject of the session, and the channel is recorded in `links` or `evidence` as RUNTIME.md 4.0 and SPEC.md 3.2 allow. The subject's name is never written as though they had said it. This is the threat model's §2.2 rule, and it holds whether or not the binding is `attested`. It is also the one duty no wrapper can take: a proxy cannot tell whether a `body` came from the person at the keyboard or from a page the model fetched.

### 4.2 What a wrapper may take

Where the harness configures a wrapper (Part 12), the wrapper is the harness for the purposes of this document and the following duties move to it. A harness that delegates MUST be able to name the wrapper on request, and MUST NOT bypass it: a call that reaches the store directly from the harness, while a wrapper is configured, is a call with no binding.

| Duty | Delegable | Why it belongs to whoever sits in the path |
|---|---|---|
| Credential custody | yes | The wrapper holds the secret; the harness is configured with a URL |
| Assertion construction (`subject`, `space`, `consent`) | yes | The wrapper knows the session; the harness may still supply the subject |
| Propagating the subject into `observe` and `decorate` | yes | The hooks' calls pass through the same envelope, so attribution is automatic (Part 12) |
| Comparing capabilities at startup | yes | One place, not every client |
| `receipt.ignored` and `field_dropped` logging | yes | The wrapper sees the response |
| Responding to `suspended` and `revoked` | yes | The wrapper holds the connection |
| One credential per binding (9.1) | yes | The wrapper holds N credentials, the harness holds one endpoint |

### 4.3 Fail closed, once, at startup

A harness — or its wrapper, where one is configured — SHOULD compare the store's **live** capability declaration (RUNTIME.md 4.7) with what it needs before the first call, and refuse to run on a mismatch: a required call declared `false`, a `system_fields` the harness cannot work with, a `protocol_version` it does not implement. An enrollment-time snapshot is a record of what was agreed, not a compatibility check — a rule keyed on a stale snapshot turns every store upgrade into a client outage, which is how a fail-closed rule gets deleted.

Where the harness cannot check at startup, it MUST NOT degrade to per-call guessing: it treats an unexpected `invalid` or a missing capability as a fatal configuration error and says so, rather than retrying with weaker attribution.

## Part 5. Spaces and grants (the shared-memory capability)

**Nothing in this part applies to SPEC.md's minimal, audit or access-controlled profiles.** It exists for RUNTIME.md Part 5's shared-memory capability, and only for its functions form. At 5.1's endpoint-per-space floor "the permission lives at the connection, not on the memory": one endpoint per space, `remember`, `recall` and `lookup` on each, OAuth decides who reaches which. That deployment needs no binding record, no grant list and no `admin` permission, and this document adds nothing to it.

### 5.1 Grants are edges, not a ladder

RUNTIME.md Part 5 offers a ladder — agent → user → team → org, narrow to wide — with `promote` and `demote` as its moves. That ladder is a convenience for moving a memory between spaces, and it is not the administration model. The working group recorded the reason: "administrative scope changes should remain non-linear rather than requiring a single linear promotion ladder" (notes, D.7, 2026-11-24).

So the unit of access here is a **grant**: an edge from a principal to a space, carrying a subset of `read`, `write`, `forget` and `share` (RUNTIME.md 3.4). A binding's `spaces` is the set of grants belonging to that harness. Edges may go anywhere: a harness may hold `write` on `team:platform` and nothing on `user:jordan`; a person may hold `read` on someone else's space; nothing requires a path between them. `promote` and `demote` remain RUNTIME.md's calls, and they change a memory's membership of a space, not the existence of a grant.

Two properties follow that a ladder cannot express, and both are the point of D.7:

- **A grant may be withdrawn without affecting any other.** `revoke(space, principal, permission)` removes one edge. Nothing cascades, and a person who loses `write` keeps `read` where the administrator left it.
- **A binding is not a member of the org because it can write to a team.** Where a memory lands and who may later read it are two decisions, taken by two grants.

### 5.2 Grant lists and their versions

RUNTIME.md 5.2 rule 6 keeps grant lists off the objects and in the manifest, "once per space with a version"; SPEC.md 4.1 carries them as `grants`; and 5.2 rule 4 gives version semantics ("A `revoke` raises the grant list's version"). This document says what a version counts and when it moves.

- A **grant list** is the set of grants on one space, with a monotonically increasing integer `version`.
- The version is raised by any change to the set: `grant`, `revoke`, or a change of a space's owner. It is not raised by a memory write, a promotion, a demotion or a forget.
- `access.acl` on a memory records `{ ref, version }` as they stood when the memory was exported or promoted, so a receiver can tell a stale copy from a current one (RUNTIME.md 5.2 rules 4 and 5).
- A grant list is **not a revision**: a change to it MUST NOT mint a memory `rev`, MUST NOT appear as a `remember`, and MUST NOT be expressible as one. This is the boundary between administration and versioning that D.7 asked to have clarified, and it settles it in one direction — grants live outside the revision graph, and `access.acl.version` is the only link between the two.
- A grant list is a **claim, not a permission**, once it leaves the store. A receiver maps principals to its own and never creates a local grant from a manifest (SPEC.md 4.1, RUNTIME.md 5.2 rule 6).

### 5.3 Principal mapping on import

RUNTIME.md 5.2 rule 2 is unambiguous: "A principal or scope belongs to the export's `origin`; the receiver maps it to its own and reports the mapping. A matching name or email is never a mapping." This document adds where the mapping is made and by whom.

- The mapping is made by a local administrator, in advance, in the administration surface: `map_principal(external, local)` (7.2). It is not made by an import, and not by a sync peer.
- Until a mapping exists, an imported memory enters the importer's own space as `private` (RUNTIME.md 5.2 rule 1) and stays there. Nothing widens.
- The imported memory keeps `access.imported` as the minting origin set it (5.2 rule 1), so the mapping can be revisited without re-importing.
- A mapping is an administrative record, not a memory. It is not exported, and a receiving store never learns who the exporter's principals are from the mapping.

### 5.4 Separation of duties

The four permissions of RUNTIME.md 3.4 govern memories. Administration needs a fifth, and it is deliberately not one of them:

- **`admin`** is a store-level permission. It permits enrolling, suspending, revoking, rotating, reading administration records, and granting or revoking `admin` on the store. It does **not** imply `read`, `write`, `forget` or `share` on any space, and it does **not** permit reading memory content. An administrator who administers a space need not be able to read it, and this document takes the position that they usually should not.
- **`admin` MUST NOT be grantable to a principal of `kind: agent`**, at any assurance, with or without confirmation. RUNTIME.md R-3 leaves open whether an agent may hold the administration functions of 5.3 and proposes "a server MAY expose them with confirmation"; for a *binding* the stricter reading is taken here, because a binding is the thing that decides what an agent may assert about a human, and an agent that can mint bindings has no boundary left to be held to.
- **`share`** on a space (RUNTIME.md 3.4) is enough to change that space's grants, and only that space's (5.2).
- **The creator of a space holds all four space permissions** (RUNTIME.md 3.4), and gains no administrative authority over it unless separately granted `admin` on the store (A-1).
- **A person always holds `forget` over their own `user:` space**, and cannot be denied it by an administrator. This is the erasure floor the threat model argues for (§5: "erasure is a user right before it is an audit feature"), and it is enforced by the admin surface, not by policy: `revoke` naming the owner's own `user:` space and `forget` is rejected with `invalid`.

Two duties are required wherever grants exist at all: an administrator MUST NOT approve their own `admin` grant, and an administration record MUST name the principal who made each change (9.3). With `admin`, `share` and the four space permissions kept apart, a single person can be enrolled as subject, actor and administrator — the single-user case — without the record losing the ability to say which hat they were wearing.

## Part 6. Consent

`consent` is the field that decides whether a memory may be kept at all, which is why RUNTIME.md 1.2 places it with the system and why a model must not reach it. Three sources, in order of precedence:

1. **A user action.** The person the memory is about says so, in the harness or in the store's own interface, and the store records it. It outranks everything below and cannot be overridden by a binding.
2. **The assertion.** Where the binding's `may_assert` includes `consent`, the harness declares it for the session, and RUNTIME.md 4.6's rule applies: the value "applies to every memory the session creates, by `remember` or `observe`, until a user action sets another".
3. **`consent_default`.** Where the binding declares one and neither of the above applies, the store uses it.

Rules:

- **The default is not a grant.** A `consent_default` of `explicit` records how the deployment treats a session it has no other information about. It MUST NOT be set wider than the administrator can justify, and a store MUST record which of the three sources produced the value it wrote — in the administration record of 9.3, keyed by `(origin, identifier, rev)`, never as a new field on the memory. Without that, "the user consented" and "the deployment assumed consent" are indistinguishable.
- **`local` assurance collapses the first two sources.** Where the subject is the operating-system user holding the credential, a user action and the session's subject are the same person; a deployment MAY treat the session as covered by that person's standing choice, and MUST still record the source as `user_action` rather than `consent_default`.
- **`consent` is not a permission and does not widen access.** It records whether keeping the memory was allowed; who may read it is `scope` and `access.*`. A `consent: explicit` memory in a private space is still private.
- **A change of `consent` is not a withdrawal.** RUNTIME.md 1.1 is explicit: "A person withdrawing consent is a forget with `reason: user_request` (U-10), never a change of `consent`." The admin surface therefore has no "unconsent" operation. `set_consent` records a state; erasure is `forget` (RUNTIME.md 4.4), which erases content and leaves a tombstone (SPEC.md 3.3.4).
- **A binding cannot hold `consent` above the subject's objection.** If a user action in the store says `none` and the harness asserts `explicit`, the user action wins and the store records the conflict (9.3). A harness has no path to overrule a person about their own data.
- **Scope of a user action.** A user action applies to the space it was taken in. A person who sets `none` in `team:platform` has not set it for `user:jordan`. Consent state per scope is the threat model's S-5; this document takes the narrow reading, so that a broad default is never inferred from a narrow choice.

## Part 7. The admin function set

Administration is a signature set first, like RUNTIME.md 5.3's. A store MAY render these as an HTTP endpoint, a CLI subcommand, a console action, or a configuration file it reads at startup (2.4); it MUST NOT render them as an agent tool (1.4). Identity is the authenticated administrator, never an argument, and every call names the principal it changes.

**Two calls are the floor.** A store that offers only `get_binding` and `revoke_binding`, plus enrollment through configuration (2.4), is conformant with 11.2. Everything else is gated by profile or capability in the right-hand column, and a store that claims neither may omit it without failing anything.

### 7.1 Enrollment and lifecycle

| Function | Needs | Profile | What it does |
|---|---|---|---|
| `enroll_harness({ harness, subjects, spaces, credential, … })` | `admin`, or the local user (2.4) | any | Creates the binding and returns `{ binding_id, credential }`, the secret once. Fails if `accountable` is not among `subjects`; fails with `assurance_unavailable` if `subjects` holds more than one entry and the store cannot verify a per-session proof, since 2.3 makes such a binding `attested` and it must not be created unverifiable |
| `get_binding({ binding_id })` | `admin`, or the harness's own credential for its own binding | any | The record, minus the secret. A harness asking about another binding is `not_found`, never a distinguishable error (RUNTIME.md 4.3) |
| `revoke_binding({ binding_id, reason })` | `admin` | any | Terminal. The credential and every session handle are dead, the record is kept, the id is never reused (2.2) |
| `suspend_binding({ binding_id, reason })` | `admin` | any | Stops accepting assertions and invalidates handles; writes and erases nothing. Reversible by `resume_binding` |
| `resume_binding({ binding_id, reason? })` | `admin` | any | Lifts a suspension. It does not un-revoke |
| `rotate_credential({ binding_id })` | `admin` | where the credential expires | Issues a new secret, returned once. The old one MAY keep working until `overlap_until` for a bounded window (8.4) and MUST stop after it |

Enrollment is the only call that can create authority, and the only one whose error a person may need to read: a store MUST return a distinguishable reason from `enroll_harness` (`subject_unknown`, `space_unknown`, `assurance_unavailable`, `capability_mismatch`), because an administrator is present to act on it. Every other surface keeps 8.1's indistinguishable behaviour.

### 7.2 Grants and principals

| Function | Needs | Profile | What it does |
|---|---|---|---|
| `grant({ binding_id \| principal, space, permissions })` | `share` on `space` | shared, functions form | Adds or widens a grant, raises the space's version (5.2). `admin` is granted through this call too, and refused for `kind: agent` (5.4) |
| `revoke({ binding_id \| principal, space, permissions })` | `share` on `space` | shared, functions form | Removes the listed permissions, raises the version. Removing the last permission leaves the edge with none rather than deleting it, so the record keeps the history |
| `map_principal({ external: { origin, id }, local })` | `admin` | shared, or any store importing | Records an import mapping (5.3). Local principals only |
| `set_consent({ principal \| space, consent })` | the person themselves, or `share` on `space` | any | Records a user action (Part 6). A person setting their own space's consent never needs `share` |

### 7.3 Records and inspection

| Function | Needs | Profile | What it does |
|---|---|---|---|
| `list_bindings({ harness?, space?, status? })` | `admin` | any, optional | `[{ binding_id, harness, assurance, spaces, status, created_at }]`. Never a secret, never memory content |
| `list_admin_events({ binding_id?, since?, kind? })` | `admin` | audit and above | The record of Part 9, oldest first, paged, append-only |
| `get_policy` / `set_policy(from, to, { mode?, rules? })` | `read` / `share` | shared, functions form | RUNTIME.md 5.3's, unchanged, referenced so a binding's `policy_ref` has something to point at. This document adds no policy language, for the reason SPEC.md Part 2 item 5 gives |

`grant`, `revoke`, `revoke_binding` and `set_policy` MUST be marked destructive in whatever carries them, and a store SHOULD require a fresh authentication — not merely a live session — for `revoke_binding` and for any grant of `admin`. RUNTIME.md 5.3 already requires a person's confirmation before a destructive function runs for an `agent` principal; here the functions are not reachable by an agent at all, so the confirmation is owed to the administrator instead.

## Part 8. Failure and revocation

### 8.1 The taxonomy

Every condition has one outcome at the admin surface and one at the runtime surface, and the two differ on purpose: the administrator needs to know which, the agent must not.

| Condition | Admin surface | Runtime surface | What is written |
|---|---|---|---|
| No credential, or an unknown one | `unauthorized` | `rejected`, `forbidden` | nothing |
| Credential expired | `credential_expired` | `rejected`, `forbidden` | nothing |
| Binding suspended | `binding_suspended` | `rejected`, `forbidden` | nothing |
| Binding revoked | `binding_revoked` | `rejected`, `forbidden` | nothing |
| `actor` not in `actors`, or not the authenticated principal | `assertion_mismatch` | `rejected`, `forbidden` | nothing; an admin event (9.3) |
| `subject` not in `subjects` | `assertion_mismatch` | `rejected`, `forbidden` | nothing; an admin event. The write is **not** re-attributed to someone else: a binding asserting a human it does not cover is a fault, not a typo |
| a `provenance_hint` entry naming a human the binding does not cover | — | accepted (RUNTIME.md 3.3) | the memory, with the entry dropped and `provenance_hint` named in `receipt.ignored`; an admin event. A hint asks for extra attribution and is refused entry by entry; an assertion claims authority and is refused whole (3.3) |
| the assertion's `space` not granted, or lacking the permission the call needs | `space_ungranted` | `rejected`, `forbidden` | nothing |
| a model-chosen `space` outside the `model_selectable` subset (3.6) | — | `rejected`, `forbidden` | nothing |
| No space named and no default | `space_ungranted` | `rejected`, `forbidden` | nothing |
| Model-supplied value in a `harness_fields` field, store reached directly, `system_fields: reject` | — | `rejected`, `invalid` | nothing; `receipt.ignored` empty |
| same, `system_fields: ignore` | — | accepted | the memory, with the field named in `receipt.ignored` |
| Unattributable write where the audit profile applies | — | `rejected`, `forbidden` | nothing (3.5) |
| Store cannot reach its identity provider | — | `rejected`, `forbidden` | nothing. It MUST NOT fall back to `declared` |

Two rules run through the table. **No new runtime vocabulary.** RUNTIME.md's receipt reasons stay as they are (`unknown_identifier`, `forgotten`, `stale`, `forbidden`, `invalid`); admin conditions collapse into `forbidden` at the runtime surface, and the distinguishable reason lives in the administration record where the person who can act on it is looking. **No silent downgrade.** There is no condition in which a failure of step 3, 4 or 5 of 3.2 results in a write with weaker provenance; the write is refused.

### 8.2 Revocation is not a delete

Revoking a binding withdraws authority; it does not touch memory. A revoked harness cannot write, recall or forget, and the memories it wrote remain, with the `provenance` they were given. Erasing them is `forget` on each (RUNTIME.md 4.4) or a space-level policy — never a side effect of an administrative call. The one exception is a store's own retention rule, which is the store's business and MUST be declared rather than assumed.

### 8.3 Suspension versus revocation

`suspend_binding` exists so that an administrator does not have to choose between "everything works" and "nothing ever works again" during an incident. A suspended binding fails every assertion and every handle (8.1) and keeps its record, its grants and its credential handle, so `resume_binding` restores the previous state exactly. Suspension MUST be used rather than revocation wherever the administrator intends to restore.

### 8.4 Bounds

There are two clocks, and they are not the same:

- **Credential and status.** A store that has minted no session handle MUST check the binding's status on every call, or cache it for no longer than a declared bound; **zero is the proposal** for revocation and suspension, because a cached status outliving a revocation is a window in which a withdrawn harness keeps writing. A store that cannot check per call MUST declare the bound in its capability declaration.
- **Session handles** (3.2). A handle is the mechanism that makes the first clock affordable, and it MAY run for the session or a declared TTL. Two constraints keep it honest: a handle MUST be invalidated by `suspend_binding` and `revoke_binding` within the same bound as a credential, and a store MUST NOT issue a handle with a lifetime longer than the status-check bound it declared.

**Rotation is the one place a delay is the safer failure.** An `overlap_until` on the old secret, declared at `rotate_credential` and not exceeding one hour, lets a harness mid-session finish rather than lose a write. Every other window in this document is zero by default, and a store that widens one MUST say so in its capability declaration — the declaration is a conformance item (11.2), not a footnote.

## Part 9. Administration records

### 9.1 Secrets

A binding's credential is a secret, and this surface is the only one that sees it.

- **A credential belongs to exactly one binding.** This is what lets `binding_id` default from the credential in 3.1, and it is why a wrapper holding N downstream credentials is one endpoint to the harness (12.3).
- The record stores a handle and a public fingerprint, never the secret and never a reversible encoding of it.
- `enroll_harness` and `rotate_credential` return the secret once; a configuration file (2.4) is the alternative, and it holds the secret where only the harness's user can read it. A store MUST NOT be able to reproduce a secret later, and a lost one is rotated, not recovered.
- A credential is never a memory, never in a `body`, and never in an export — which restates SPEC.md 4.4 for the one class of secret this protocol itself creates. A store that recognizes a credential in a body SHOULD refuse the write and record the refusal as an administration event rather than in the memory.

### 9.2 The record is separate from the export

Administration events name principals, permissions and the handles of secrets. They are exactly the material SPEC.md 1.2 keeps out of runtime reads and SPEC.md 4.4 keeps out of exports, so:

- An administration record MUST NOT be included in a memory export, in a manifest's `grants`, or in a sync payload. What travels is the grant list, as a claim with a version (5.2).
- A store MAY export its administration record under its own mechanism for its own auditor. That export is not an OMP export and MUST NOT be presented as one.
- An administration record is not a memory and MUST NOT appear in `recall` or `lookup`, which restates RUNTIME.md 1.2's "tombstones, audit records: not writable, MUST NOT be returned".

### 9.3 The event shape

```ts
type AdminEvent = {
  id: string;                     // opaque, unique within the store
  at: string;                     // ISO 8601
  by: string;                     // the authenticated administrator; never an argument
  binding_id?: string;
  kind: "enrolled" | "suspended" | "resumed" | "binding_revoked" | "credential_rotated"
      | "granted" | "grant_revoked" | "consent_set" | "principal_mapped"
      | "assertion_rejected" | "field_dropped" | "unattributable_write" | "consent_conflict";
  subject?: string; principal?: string; space?: string;
  from?: unknown; to?: unknown;    // the change, for grant and consent events
  reason?: string;                 // required for suspended, binding_revoked, grant_revoked, assertion_rejected
  source?: "assertion" | "user_action" | "consent_default";   // for consent_set (Part 6)
};
```

Four kinds are not administrator actions and are recorded anyway, because they are what a person will need to read after an incident: `assertion_rejected` (someone tried to speak for a human they do not cover), `field_dropped` (a model set a field the harness owns), `unattributable_write` (3.5) and `consent_conflict` (Part 6). They are appended by the store, not by the harness.

### 9.4 Where the audit profile's delete record lives

SPEC.md Part 6 requires "a record of when each delete occurred, who performed it and why (3.3.4)", and allows that "exporting this record is optional". It does not say where the record sits, and this document proposes the answer: **it is an administration record**, an event of kind `binding_revoked`-sibling shape with `reason`, `by` and `at`, keyed to the tombstone's `(origin, identifier, rev)`.

The two records are deliberately not merged. The tombstone of SPEC.md 3.3.4 carries what a *receiver* needs and must stay minimal, because it travels; the administration record carries what the *operator* needs and never travels at all. They are two records of one event, joined by the identifier and `rev`; whether a store keeps one log or two is A-8.

## Part 10. What this document does not decide

Each of these stays with its owner, and naming them is part of the proposal:

- **The memory object.** No field is added (1.4).
- **The profile set.** Every profile name is SPEC.md's (Part 11). In particular, whether RUNTIME.md 5.2's `access.*` fields are ever required is RUNTIME.md's R-6, and A-11 gives the test that decides whether SPEC.md's access-controlled profile and RUNTIME.md's shared-memory capability should later merge.
- **The policy language.** SPEC.md Part 2 item 5 and RUNTIME.md 5.3 leave the mode and rules of a promotion policy to the implementation. `policy_ref` points at one; it does not define one.
- **The identity scheme.** SPEC.md I-15b and RUNTIME.md Part 2 leave who a principal is to the binding's authentication. This document says which identity is the subject and which is the actor, and how the store tells them apart; it does not say how either is authenticated.
- **The shared-memory ladder.** RUNTIME.md Part 5 keeps `promote` and `demote`. This document keeps grants non-linear (5.1) and neither replaces nor requires the ladder.
- **Storage, logging backend and retention** of administration records. RUNTIME.md Part 2 and SPEC.md Part 2 leave these to implementations.
- **Transport.** Whether the admin surface is HTTP, a CLI on the store's host, a console or a configuration file (2.4) is the binding's choice. The MUST is that it is out of band (1.4), and Part 12 says what satisfies that in each shape.

## Part 11. Conformance

### 11.1 This document declares no profile

Every profile name this document keys to is declared by SPEC.md Part 6. ADMIN.md adds obligations to those names; it does not add a name, and a store's manifest `profiles` list (SPEC.md 4.1) never carries an admin-specific value.

That requires one observation about the current text, offered rather than assumed: SPEC.md Part 6 names profiles of two different kinds in one list. `minimal`, `audit` and `access-controlled` are claims about an **artifact** — a receiver can check the last of them by counting memories without `scope`. `runtime`, `passive`, `shared` and `sync` are claims about a **running service** — no receiver can check them from an export, and RUNTIME.md 4.7 already has a place for them, the capability declaration. This document consequently keys its obligation columns to the artifact names and treats the service names as capabilities; the reorganisation of SPEC.md Part 6 that would make the split explicit is a separate proposal and nothing here depends on it (A-11).

### 11.2 The floor

These hold whenever a binding record exists, whatever profile is claimed. They are not a profile; they are what "bound" means.

- The derivation rule of 1.3, and the two-identity separation.
- `assurance` derived per 2.3, including the rule that more than one subject requires `attested`.
- Verification per 3.2, or a session handle with the constraints of 8.4.
- Request-field ownership per 3.6 (except among `model_selectable` spaces), with `receipt.ignored` populated.
- `system_fields` declared and honoured where the store is reached directly (RUNTIME.md 1.2).
- The harness duties of 4.1, or a wrapper that takes the delegable ones (4.2), and 4.3's refusal to degrade on a mismatch.
- `admin` not grantable to a principal of `kind: agent` (5.4).
- An administration record of enrollment, suspension, revocation and rotation (Part 9).

### 11.3 The matrix

| Obligation | `minimal` | `audit` | `access-controlled` | `shared` (capability) | `sync` (capability) |
|---|---|---|---|---|---|
| A binding before a write | no — 3.4 | no; attribution is required, a binding is one way to supply it | **yes** — `scope` must derive from an identity and a destination (3.3) | only in the functions form; none at the endpoint-per-space floor (Part 5) | no |
| A `kind: human` entry on every memory | no | **yes** (SPEC.md Part 6) | yes | yes | no — RUNTIME.md 3.3 writes `kind: system`, `contribution: imported` |
| An unattributable write | allowed | **rejected** (3.5) | rejected | rejected | n/a |
| `accountable` (I-3b) | — | required where more than one human appears | — | — | — |
| `scope` on every memory | no | no | **yes** | MAY be omitted at the endpoint floor (RUNTIME.md 5.1) | n/a |
| Grants and their versions (Part 5) | — | — | MAY be static | **required** in the functions form | — |
| Administration record (Part 9) | — | **required** — it is SPEC.md's delete record (9.4) | SHOULD | required | SHOULD |
| Separation of duties, `map_principal` (5.3, 5.4) | — | — | — | **required** in the functions form | `map_principal` where imports cross stores |

### 11.4 What each column costs

Written for the person deciding whether to claim it.

- **`minimal`** costs nothing and requires nothing. Implement RUNTIME.md Part 4, write `provenance` when you can and omit it when you cannot (SPEC.md 3.1), and stop. No record, no credential, no assertion, no admin surface.
- **`audit`** costs a `subjects` list (or an `accountable` human), the refusal of unattributable writes (3.5), and an administration record (Part 9) — which is a requirement SPEC.md already makes and this document only gives a home (9.4). `local` assurance is enough: a single-user store whose OS user is the person named can claim the audit profile.
- **`access-controlled`** costs a binding, because `scope` has to derive from something, and a grant list, which may be static. It does not cost the functions of Part 7, and it does not cost spaces.
- **`shared`** costs the functions form: grants with versions, `map_principal`, separation of duties, and `attested` wherever one binding serves several humans. At the endpoint-per-space floor it costs nothing beyond connection-level authentication, and this document adds nothing there.
- **`sync`** costs `actors` admitting `kind: system` and `map_principal` where principals cross stores. A peer presents no subject, so it holds no `subjects` and asserts nothing about a human.

### 11.5 Federation and sync as clients of this surface

Both are already named in SPEC.md Part 6 and RUNTIME.md 6.3–6.4, and neither is a special case if the two rules below hold.

**A federation layer is a binding holder in its own right.** RUNTIME.md 6.4 requires that "identity passes through to each server unchanged" and that the layer "MUST NOT widen access" (U-11). Under this document that has a mechanical meaning: the layer holds one assertion per downstream store, and it cannot assert a subject it was not itself given. A layer that receives an assertion for `user:jordan` may present `user:jordan` downstream and nothing else; a layer that invents a subject is asserting a human its own record does not cover, which 8.1 refuses. It is also where credential multiplication belongs: the layer holds N credentials, the harness holds one endpoint (12.3).

**A sync peer is an actor, not a binding holder.** RUNTIME.md 6.3 syncs revisions with no session and no human present. It therefore presents no assertion, holds no `subjects`, and its writes are attributed as RUNTIME.md 3.3 already says: `{ id: <the receiving origin>, kind: system, contribution: imported }`. The consequence for the matrix above is the `sync` column: `actors` must admit `kind: system`, and a store claiming the audit profile must not read an imported entry as satisfying its `kind: human` requirement — the accountable human named at the exporting origin is a claim (SPEC.md 4.5), and the importing store's own accountability comes from its `accountable` binding or its review.

## Part 12. Deployment topologies

Three shapes satisfy this document, and the protocol should not care which is used. What it does care about is that in every shape, the party presenting the assertion is not the party the model can drive.

### 12.1 In-process

The harness is the binding holder: it holds the credential, builds the assertion, strips the fields of 3.6, and carries the duties of 4.1. This is the shape every harness author starts with and the one Part 4 is written for. It is fully conformant and it is the only shape available to a harness whose tools are in-process and whose store is a local file.

### 12.2 Wrapper or sidecar

A process between the harness's tool calls and the store. The harness is configured with the wrapper's address and a session descriptor, and the wrapper takes the delegable duties of 4.2. Concretely, the wrapper:

- holds the credential and presents it downstream, so the harness never holds a secret (4.2);
- constructs the assertion from the session descriptor and its own binding record — in the common case the harness supplies only the subject, or nothing at all where the wrapper resolves the subject from the OS user (`local`) or from a token it exchanged (`attested`);
- strips `space`, `session_id`, `provenance_hint` and `idempotency_key` from model-originated calls before they leave, which it can do precisely because it sees the tool-call payload (3.6, 4.1 duty 2);
- attaches the same envelope to `observe` and `decorate`, so attribution in the passive surfaces is automatic rather than a second implementation;
- compares capabilities at startup (4.3), holds the session handle (3.2), and turns `suspended` and `revoked` into a session teardown (8.1).

With a wrapper, the harness owes three things: hand the wrapper the session's subject, never expose the envelope to the model, and do not launder a derived memory (4.1). That is a defensible ask of a harness author, and it is the ask this document would like to be judged on.

### 12.3 Gateway

One endpoint in front of N stores, each with its own binding. RUNTIME.md 6.4's federation layer and 6.3's bridge server are both this shape. It is a binding holder at each downstream store (11.5), so it carries the constraint of 12.4 once per downstream connection, and it holds the credentials the harness would otherwise multiply. A gateway MUST NOT present a subject to a store whose binding does not cover that subject, whatever the harness told it.

### 12.4 The one constraint no topology escapes

**The store must be able to tell a harness call from a model call.** If the model's tool reaches the same listener with the same token, the model *is* the harness, every duty in Part 4 is void, and the binding certifies whatever the model chose to say. A wrapper that accepts a plain header from anything that can reach it has moved work out of the harness and given nothing back.

What satisfies it, in the order a deployment is likely to reach for them:

| Mechanism | Satisfies | Fails when |
|---|---|---|
| A unix socket (or named pipe) writable only by the harness's user, with store-side checks on the peer | `local` | The model runs as the same user and can open the socket — which is why this is a claim about process supervision, not about the protocol |
| A per-process token minted at harness launch and not in the model's environment | `declared` | The token leaks into a tool subprocess, a log, or a shell the model can drive |
| mTLS or a token exchange where the harness's own credential is the actor and the human's is the subject | `attested` | The harness hands its own credential to the model's tools |

A deployment MUST declare which mechanism it uses, in the binding record's `assertion_channel` and in its capability declaration. A conformance test can check that the admin surface and the runtime surface require distinct credentials (7.1, 1.4); nothing in the protocol can check the process supervision that makes 12.4 true, which is A-9, and the honest position is that the mechanism is declared rather than verified.

## Part 13. Open questions

- **A-1.** Is `admin` a fifth, store-level permission (5.4) as proposed, or a role the store defines for itself? The proposal keeps it out of the four of RUNTIME.md 3.4 so that administering a space and reading it stay separable. The alternative is to let RUNTIME.md 5.3's `share` cover it, which would let anyone who can share a space re-enroll the harness that writes to it.
- **A-2.** Does the binding record ever need to travel — to a sync peer, or to a second store the same harness uses? Proposed: never (9.2). The counter-case is a harness that must prove to a new store what it was allowed to do at the old one, which today is answered by the grant list in the manifest (SPEC.md 4.1).
- **A-3.** Does the binding's `assurance` need to reach the memory, as the channel trust class the threat model asks for (S-2), or does it stay in the store's own record? Proposed: stay, for the reason the memory object is closed here (1.4) — but a receiver of a memory written under `assurance: local` has no way to tell it from one written under `attested`, and that may matter more than field minimalism.
- **A-4.** How long may a store cache a binding's status (8.4)? Proposed: zero for revocation and suspension, one hour maximum overlap for rotation, with session handles and the status bound tied together so a handle can never outlive a revocation.
- **A-5.** Is a session handle (3.2) enough to replace the handshake RUNTIME.md R-5 asked about, or is a negotiated session still wanted before the first write? Proposed: the assertion is the handshake, re-sent until a handle exists; the handle is an optimisation, not a negotiated state, so that a stateless client loses nothing by never taking one.
- **A-6.** What provenance does a scheduled or unattended write produce? Proposed: the actor alone outside the audit profile and refusal inside it (3.5); a `kind: system` entry naming the scheduler, which RUNTIME.md 3.3 allows, does not discharge the audit profile because cadence cannot make anyone accountable.
- **A-7.** May a `consent_default` ever be wider than `implicit`? Proposed: no. A deployment that defaults to `explicit` for sessions it knows nothing about is making a claim about a person it has not asked, and Part 6's requirement to record the source is the smallest mitigation if the group keeps the field at all.
- **A-8.** One log or two, for the audit profile's delete record (SPEC.md Part 6) and the administration record (Part 9)? Proposed: two records of one event, as 9.4 argues, joined by `(origin, identifier, rev)`.
- **A-9.** Is "out of band" (1.4) enforceable at all, or only declarable? 12.4 lists the mechanisms and what each fails on. Proposed: a conformance test can check that the surfaces require distinct credentials and nothing stronger; the residual risk is named rather than solved, and a wrapper config that shares a token with the model's tools MUST NOT be described as satisfying 12.4.
- **A-10.** Where does principal mapping belong — the administration surface (5.3) or the sync binding (RUNTIME.md 6.3)? Proposed: administration, because a mapping is a decision a person makes once, not a step a sync performs repeatedly.
- **A-11.** Should SPEC.md's access-controlled profile and RUNTIME.md's shared-memory capability later merge? Proposed: **not yet, and only on one condition.** Merge if and only if RUNTIME.md R-6 resolves to "the fields of 5.2 are required": at that point `shared` acquires an artifact obligation a receiver can check, and it becomes one claim about one object rather than two claims about two things. While 5.2 stays a SHOULD, they are different kinds of claim — the artifact profile is checkable in an export, the capability is checkable only against a running service (11.1) — and collapsing them would either strand the `ACL-required` tier of SPEC.md 1.2 or delete RUNTIME.md 5.1's endpoint-per-space floor, which is the cheapest entry into multi-user access control. If the group merges anyway, the surviving name should be `access-controlled`, `scope` should be required in it, and the cost of removing 5.1's floor should be recorded with the decision.

## Appendix A. Sources

This proposal reads the editors' draft v0.6.1 and RUNTIME.md v0.1 as its two givens, and takes its subject from the working group's own hand-off: D.7 of the 2026-11-09 notes records that access control requirements and the access-controlled profile (U-7) were deferred to an administrative specification proposal on 2026-11-24, with the caveat that "administrative scope changes should remain non-linear rather than requiring a single linear promotion ladder" and that the overlap between scope changes, commit objects and versioning needs further discussion. Sections 5.1, 5.2 and 5.4 answer those two points.

The threat model of 2026-10-14 supplies the framing none of the drafts had: that memory security is a pre-inference concern (§1), that a decorating supervisor holds the highest privilege in the system (§2.1, S-1), that heuristic provenance is laundering and the same argument applies to every extraction pipeline (§2.2), and that erasure is a user right before it is an audit feature (§5). Sections 1.3, 4.1, 5.4 and Part 6 follow from those four claims.

Two of this document's positions come from outside the working group's record and are stated as proposals rather than findings: that a binding with more than one subject must be `attested` (2.3), and that conformance should be keyed to the profile names SPEC.md already declares rather than to a ladder this document invents (Part 11). The first is an argument from what a single credential can launder; the second is an argument from what a receiver can check in an export.

Where the group leaned one way, the body states it as a proposal rather than attributing it; every unattributed position is the author's. The per-person record is not kept in this document.
