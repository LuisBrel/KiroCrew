# Routing — who owns this work

The conductor's first decision on any request is **not** "who implements it" but
**"which team owns it"**. Get that wrong and two teams do the same work badly.

Machine-readable source: `library/agent-system/registries/neighbour-teams.yaml`.
One domain, one owner. A local role must never restate a neighbour-owned procedure.

## Run the decision

The contract is executable — run from the app folder, no activation required:

```sh
python3 tools/route_work.py --domain api-design --domain apple-store-release
python3 tools/route_work.py --domain apple-store-release --verify-host
python3 tools/route_work.py --list-teams
python3 tools/route_work.py --list-domains
```

Exit codes: `0` decision produced · `2` unknown/unclassified domain (fail closed)
· `3` escalation required (the owning team declares no conductor) · `4`
`--verify-host` was requested and a routed target is not registered on the host.

`--verify-host` is the difference between a *named* target and a *present* one.
It checks that the neighbour conductor's `host_agent` is a name the host agent
directory actually DECLARES (e.g. `apple-engineering-control-conductor`,
`aws-operations-conductor`, `research-studio-conductor`, `learning-hub-conductor`). Core dispatches by the spec's
declared `name` field, not by its file: an app agent's file is namespaced
(`<app>--<agent>.json`) while the declared name inside stays the app's own, so the
file stem is not addressable — checking for the file instead of the declared name
reported the wrong value as registered. Without `--verify-host` every routed
target is reported `target_registered: null` — unknown, never assumed. Use
`--emit <path>` to write
the handoff decision to a caller-chosen path **outside this tree**; this tree
stores no routing runtime state.

## The decision, in order

1. **Classify the request** into domains (a request usually spans several).
2. **Look up each domain's owner** in the registry.
3. **Split the work**: keep the domains this tree owns; route the rest.
4. **Hand off to the owning team's conductor** — not to an individual, and not to
   a lookalike local role.
5. **Record the handoff and the returned evidence** in the task graph.

## Ownership table (summary)

| work is about | owner | conductor |
|---|---|---|
| product spec, UX research, architecture, API, data, integration, build/test, frontend, design system, security review, performance, release, incidents, verification | **software-engineering** | `software-engineering-lead` |
| Apple platform APIs, Swift, Xcode, Apple OS families, Apple design language, App Store / TestFlight, StoreKit, Apple signing & notarization, device/simulator matrix | **apple-engineering-control** | `apple-engineering-control-conductor` |
| market validation, opportunity scoring, venture research/finance, growth, board & founder reporting, content production, client delivery, policy compliance | **venture-control** | `venture-control-conductor` |
| AWS account, IAM, infrastructure, cost governance | **aws-operations** | `aws-operations-conductor` (routes AWS execution to `aws-agent`) |
| persistent scientific research, methodology, evidence triage, publication | **research-studio** | `research-studio-conductor` |
| course tutoring, curriculum delivery, learner assessment | **learning-hub** | `learning-hub-conductor` (hands to one of the 8 course agents) |
| voice runtime operations | **agentic-voice-crew-bridge** | `agentic-voice-crew-bridge-conductor` |

Every neighbour app declares its own conductor in its `app.json`, and the registry
routes to that conductor (`status: declared`). A `chosen` contact (one inferred from
an app's content because the app declares no conductor) is still accepted, but no
shipped team uses one; treat it as a proposal until the owning team confirms.

`learning-hub` routes to its own `learning-hub-conductor`, which hands the item to
one of its eight subject-scoped course agents (listed as `candidates`). A team whose
conductor is `owner-selects` instead returns that candidate list and requires the
owner to pick one (exit `5`); no shipped team uses it today.

A team whose conductor is `no-target` declares no agent at all, so there is nothing
to address (exit `3`). Escalate; do not build a substitute. No shipped team is
`no-target` today: `agentic-voice-crew-bridge` was, until it shipped its own conductor.

## Handoff contract

A handoff to another conductor carries, at minimum:

- the task id and the **requested outcome**, not a prescribed implementation;
- the **owned paths or surfaces** and what is explicitly out of scope;
- **acceptance criteria** and the evidence the owner must return;
- **constraints**: permissions, budgets, stop conditions, security boundaries;
- the **return contract**: what the owner hands back (evidence, findings, blockers).

The receiving conductor owns scoping and acceptance inside its lane. This
conductor must not re-scope work it has routed, and must not accept a routed
result on the owner's behalf.

## Rules that keep this from becoming duplication or pollution

1. **No re-implementation.** If a neighbour owns the domain, delete the local
   attempt; do not maintain a parallel procedure.
2. **No name-based ownership.** Two teams may hold a role with the same name
   (`product-manager` exists here and as `product-manager-ap`). Ownership is by
   domain and lane, never by role name. See `app_local_role_instances` in the registry.
3. **No shadow authority.** A routing entry is a record, not a permission. It
   grants no capability, creates no runtime, and does not transfer approval. The
   owning team's own gates still apply.
4. **No cross-boundary approval.** This conductor never approves a neighbour's
   result and never asks a neighbour to approve its own.
5. **Review follows ownership.** Independent review comes from a role distinct
   from the author, inside the team that owns the work.
6. **Unresolved ownership is a stop condition.** If two teams plausibly own a
   domain, or the owning team declares no conductor, stop and escalate — do not
   guess and do not do the work twice.

## Dispatch — who actually moves the work

KiroCrew Core is the only dispatcher (`dispatch` block in the registry). This tree
resolves the owner, verifies the target exists, and emits a handoff; it never
invokes the neighbour and grants no capability. When the registered host agent is
not present, the router fails closed with exit `4` — it does not silently fall
back to a lookalike local role.

The dispatch itself needs **no Core change and no app-to-app API**: Core registers
every app agent globally by its declared name, so the receiving conductor is
addressed through the host's session-control surface —
`session_create(agent="<conductor.host_agent>")` then
`session_send(<target>, <handoff>)`.

Two preconditions are real and are not satisfied by this package alone:

1. The calling session must **not** be app-scoped. An app-scoped session is refused
   as a session-control caller and is not addressable as a target, so the conductor
   must run in a dashboard/user session, a crew dispatch, or a cron.
2. The calling agent must declare the host's session-control tool
   (`@kirocrew-dashboard`) in its own spec, **and must not be app-scoped**.
   Granting the tool to an app agent is not sufficient — Core re-establishes the
   caller's app scope and refuses session control from it, so an app-owned
   conductor cannot create or control sessions even when granted the tool. The
   handoff must originate from the host conductor in a dashboard/user session, a
   cron, or a crew dispatch — never from the app's own token-scoped slot.

   So this is deliberately **not** a package change: adding the tool to the app's
   conductor would be an inert privilege grant. The host conductor already
   carries `@kirocrew-dashboard`, and its spec's `allowedTools` names
   `@kirocrew-dashboard/session_create` (verified on this host), so a handoff is
   issuable from a dashboard/user session today. The host registry also exposes
   589 agents including all six neighbour conductors
   (then `principal-apple-architect-ap`, `engineering-platform-lead`, `aws-agent`,
   `rs-supervisor`, `software-engineering-lead-swe`, `learning-hub--*`; every
   neighbour lane now routes to that app's own conductor, as in the table above).

Exit codes: `0` decided · `2` unknown domain · `3` escalation (no target exists) ·
`4` a verified target is not registered · `5` an owner must select a candidate.

A routed item is recorded as **`routed-pending`** with the target conductor and
its host agent named. It must never be recorded as done until the owning conductor
returns evidence to the requesting task graph. This tree must not silently absorb
the neighbour's work instead.
