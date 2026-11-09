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
`session_create` then `session_send`, and tags it with `chat_tag_assign` (and
`chat_tag_create` when the tag is new), all held as per-tool `@kirocrew-dashboard`
refs and never auto-approved. Chats are filed by piece of work, one folder per
client project (`Venture/{client}--{project}`) or own product (`Venture/{product}`)
and `Venture/Company` for the rest; the role is the tag `role:<agent>`, never a
folder. Each start waits for the person's explicit yes:

1. Run `tools/folder_for.py --agent <agent> (--client <client> --project <project>
   | --product <product> | --company) --json` and propose the agent name, the
   folder and tag it prints, a title starting with its `title_prefix` and the
   seed text, then wait for the explicit yes.
2. `session_create` with `agent` always set (an omitted agent inherits the
   caller's) and `folder` set to that folder; the first start makes it.
3. `chat_tag_assign` the tag on the session key it returned; when no tag of that
   name exists, `chat_tag_create` it once and assign it by the returned id.
4. `session_send` the agreed seed to that session key, and to no other session.
5. Report the key, folder and tag. A started session is not finished work.

`setup/session-folders.json` declares `Venture`, `Venture/Conductor` and one
folder per agent, for opening a specialist by hand; it is not the filing rule.
Core refuses a start from a session an app opened (`app_scoped_caller`) and when
`agent.session_control` is off. Then write a handoff instead (exact agent name,
target folder, tag, seed text) for the person's `kirocrew-conductor` session.

### Software engineering

Venture builds no software. `product-lead` writes the hand-off packet into the
project's `spec/` folder (`handoff.json` and `spec.md`, see `swe-handoff`), and the
conductor proposes a start of `software-engineering-lead-swe` in the
`swe_folder` that `tools/folder_for.py` prints
(`Software Engineering/{client}--{project}/Conductor`, the same name as the Venture
folder), by the same gated procedure; the seed names `{client}--{project}` as the
project its chats use, and a conductor chat gets no role tag. That app reads `spec/` only and writes only the project's `swe/`
folder. The seed carries no prices, contract terms or client contact details. If
the name does not resolve (`agent_unresolved`) or the app is not installed, keep
the packet and say so; the person can take it to any builder.

### Apple build, test and release

`product-lead` plans Apple targets and writes plan files; no Venture role runs a
build, a test, signing or a release. Native Apple engineering belongs to the Apple team of the
`software-engineering-control` app: its conductor `software-engineering-lead-swe`
and its seven -ap agents. Signing, notarization, App Store submission and
TestFlight distribution stay the person's; that team only prepares them. Real
Apple build and test work and release preparation go to that team only when the
Venture page shows `Apple team: present`. That line reads Core's own agent list
(`GET /api/agents/installed`) and needs the declared names of the conductor and
all seven -ap agents, each in the file Core writes for that app's agent; a missing
-ap agent means that app's Apple group is off. It never reads files on disk, a
version or an install path. The start is then the same gated procedure, with
`agent` set to `software-engineering-lead-swe`, exactly as the page shows it, and
`folder` set to `Software Engineering/Conductor`, that app's own folder, or the
work's `swe_folder` when the plan belongs to a client project or a product.
`not present` and `unknown` both keep the work a plan inside Venture, owned by
`product-lead`. A `session_create` refusal with `agent_unresolved` means not
present: keep it a plan and do not try another name.

## Required receipt fields

When a host readback is available, preserve `eventId`, `runId`, `occurredAt`,
`actor`, `kind`, `direction`, `receiptId`, `status`, source, and freshness. When
it is not available, render `unknown` rather than inferring from a static seed.
