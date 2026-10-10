---
name: venture-control
description: Operate the Venture Control app: read Core-materialized agents, native Tasks, Artifacts and Knowledge as owner readback, keep requested, effective and unknown values separate, and never create a second approval store or event ledger.
---

# Venture Control

Venture Control is the company-facing projection for KiroCrew. KiroCrew Core
owns runtime identity, roster, sessions, model routing, approvals, events, and
audit receipts. This app owns venture records, evidence references, decisions,
and the presentation of those core facts.

## Operating rules

- Keep requested, effective, rejected, and unknown values separate.
- Do not treat a manifest, catalog, fixture, or enabled flag as proof that an
  agent is running or that a capability is usable.
- Do not read retired legacy systems at runtime. Imported provenance belongs
  in a staged record, not in a live dependency.
- Do not create a second approval store or event ledger. Render host state and
  link decisions to host receipts.
- Keep external browsing, communication, publishing, spending, deployment, and
  unattended scheduling disabled until KiroCrew supplies an explicit approved
  capability and receipt.

## Starting agent sessions

The conductor starts a Venture specialist with KiroCrew's own session tools,
`session_create` then `session_send`, held as per-tool `@kirocrew-dashboard`
refs and never auto-approved. Each start waits for the person's explicit yes:

1. Propose the agent name, its folder from `setup/session-folders.json`, a title
   and the seed text, then wait for the explicit yes.
2. `session_create` with `agent` always set (an omitted agent inherits the
   caller's) and `folder` set to that Venture folder.
3. `session_send` the agreed seed to the session key it returned, and to no
   other session.
4. Report the key. A started session is not finished work.

Core refuses a start from a session an app opened (`app_scoped_caller`) and when
`agent.session_control` is off. Then write a handoff instead (exact agent name,
target folder, seed text) for the person's `kirocrew-conductor` session.

### Apple build, test and release

Venture's Apple roles plan and write files; none of them runs a build, a test,
signing or a release. Real Apple build, test and release work goes to the Apple
team app (`apple-engineering-control`) only when the Venture page shows
`Apple team app: present`. That line reads Core's own agent list
(`GET /api/agents/installed`) and needs the Apple conductor's declared name in the
file Core writes for that app's agent; it never reads files on disk, a version or
an install path. The start is then the same gated procedure, with `agent` set to
`apple-engineering-control-conductor`, exactly as the page shows it, and `folder`
set to `Apple Engineering/Conductor`, that app's own folder. `not present` and
`unknown` both keep the work a plan inside Venture, owned by `apple-planner`. A
`session_create` refusal with `agent_unresolved` means not present: keep it a plan
and do not try another name.

## Required receipt fields

When a host readback is available, preserve `eventId`, `runId`, `occurredAt`,
`actor`, `kind`, `direction`, `receiptId`, `status`, source, and freshness. When
it is not available, render `unknown` rather than inferring from a static seed.
