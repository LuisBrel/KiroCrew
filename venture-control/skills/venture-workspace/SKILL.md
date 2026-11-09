---
name: venture-workspace
description: Coordinate the Venture chat folders (one per client project or product, Venture/Company for everything else, the role as a tag), hand-offs to the software-engineering-control app and evidence coverage in one workspace, without changing ownership or granting execution permissions.
---

# Unified Venture workspace

One main Venture folder holds one chat folder per piece of work, one level deep: a client
project's chats go in `Venture/{client}--{project}`, an own product's in `Venture/{product}`,
and all other company work (the week, admin, finance, growth, pipeline, library) in
`Venture/Company`. The role is a tag on the chat (`role:<agent>`), never a folder, and the
title starts with `[<folder name>] `; `tools/folder_for.py` prints all three. A client project
also has its own folder on disk under `Business/Clients/`.
Building software, web or Apple, belongs to the software-engineering-control app, and AWS to
its `aws-operator-swe`; Research and Finance are internal modules with their own record tabs.

## Native execution and deliverables

For a multi-step work request, load [references/native-work.md](references/native-work.md).
Use KiroCrew's existing Task Runner for durable execution and its native Artifacts
library for admitted deliverables. Keep only one Venture overview; do not create
another task queue, artifact database, approval service or dashboard. Research
and Finance retain specialist record pages, not competing company overviews.

The coordinator plans and routes; Task Runner owns execution state. A TaskRunner
step does not automatically select a specialist. Use only host-verified delegation
or supported native workflows, and retain an actual independent review identity.
Record native task/run IDs plus artifact slug, version, source revision, evidence
and review state. A planned artifact is not a saved artifact; unavailable tools or
private-session restrictions must be reported, never bypassed with a global store.

## Agent routing

Route each request to one agent and start it in the folder of its piece of work, with its role as a tag: `tools/folder_for.py --agent <agent> (--client <client> --project <project> | --product <product> | --company) --json` prints the folder, the tag and the title prefix, and the conductor takes them from there, never typing a folder by hand. Venture builds no software: `product-lead` writes the hand-off packet and the conductor offers it to the software-engineering-control app (`software-engineering-lead-swe`) in the `swe_folder` that folder_for prints, the same name as the Venture folder. A client project's chat goes in that project's own folder whatever the role. `setup/session-folders.json` declares `Venture`, `Venture/Conductor` and one folder per agent, only for opening a specialist by hand. The conductor proposes the start and waits for the person's yes; this list grants no tool and dispatches nothing.

- `venture-control-conductor`: the front desk in Venture/Conductor; explains the app, plans, and proposes each start.
- `chief-of-staff`: the week: morning brief, weekly board, priorities and the decision register; company goals into tasks with one exact capability each.
- `operations-admin-lead`: company setup, the tools and subscriptions register, account-access review, insurance renewals and the tax calendar; never buys, cancels, changes access or files.
- `legal-contracts-reviewer`: drafts and reviews contracts and NDAs for the Founder or a qualified lawyer; never signs, accepts or gives legal advice.
- `policy-compliance-reviewer`: the code of conduct, the legal gate for outreach and the AI Act notes.
- `security-privacy-reviewer`: data processing agreements with their AI-tool annex, records of processing, breaches and data requests.
- `final-verification-agent`: checks every draft before the Founder sees it: facts, rules and check dates, promises, client data and red flags; never self-approves.
- `incident-commander`: business incidents and the 72-hour breach clock; system incidents go to the software-engineering-control app.
- `people-contractors-lead`: contractor briefs, onboarding and offboarding checklists and the contractor register; never hires, offers, signs or grants access.
- `data-metrics-lead`: company KPIs (MRR, churn, pipeline, cash as reported), product analytics and the monthly metrics snapshot; never invents a figure or connects to a live system.
- `finance-lead`: forecasts, runway, unit economics, prices and business plans.
- `bookkeeping-lead`: drafts books, invoices and tax-prep notes for an accountant's review; never files, pays, submits or sends.
- `growth-marketing-lead`, `content-production-lead`: profiles, platforms, posts and case studies.
- `sales-lead`: the sales pipeline, discovery calls, proposals and outreach drafts.
- `lead-researcher`: finds and checks possible clients in public business sources and checks their websites; never contacts anyone.
- `client-delivery-lead`: client delivery, status reports, change requests and acceptance; each client project gets its own chat folder, `Venture/{client}--{project}`.
- `customer-success-lead`: support, retainers and referrals.
- `product-lead`: a client's problem or a product goal into scope, a spec, acceptance criteria, a task graph and the hand-off packet for the software-engineering-control app; Apple targets too; never builds.
- `ux-researcher`, `product-designer`: user and market research, flows, interface wording and accessibility notes for the packet.
- `knowledge-curator`: the rules library and its monthly refresh, and the research records, briefs and experiment evidence.
- `research-opportunity-lead`: research and opportunity scoring for own products later, and the monthly link check of the rules library.

## Start with the task, scope and mode

Record repository, exact candidate revision, owner, affected services/data,
acceptance criteria, budget, external effects and rollback expectation. Unknown
scope is a blocker, not permission to investigate unrelated private material.

- **Teach me:** explain one objective, assign a manageable learner task, inspect the
  actual attempt, correct the first gap, and record evidence only as a proposal the
  learner confirms.
- **Build with me:** divide responsibilities explicitly, scaffold agreed steps,
  review/debug the learner's work and verify integration.
- **Execute and report:** complete the authorized bounded work and report changed
  artifacts, exact checks, unavailable checks, residual risks and recovery status.

No mode changes permissions. Agent output is never independent learner mastery.

## Relevant skills, not every skill

Web and Apple work is built in the software-engineering-control app; its `ui-designer` and
`security-review` skills apply there, not in Venture. There is no separate browser QA skill: report browser coverage you
could not check. Verify that the installed host actually exposes these capabilities. A repository pointer is not runtime availability. Preserve the
existing tokens and component system. Require realistic states, form errors,
keyboard/focus semantics, text scaling, responsive behavior, reduced motion,
recovery paths, behavioral tests and representative browser renders.

For AWS load only the canonical `aws-operator-swe` / `aws-cli` authority, with its plan,
credits, identity, coverage, pre-write and website-specific gates. Never clone an
AWS executor or bypass its denied/unknown result. No AWS call is made by this skill.

## Risk-based change route

Scope -> product/architecture -> appropriate implementer -> independent review
-> reproducible tests -> owner approval for external effects -> staged rollout
-> live readback -> recovery evidence -> report. High-risk auth, IAM, DNS, public
endpoints, sensitive data, migrations, production changes or financial effects
require their specialist reviews. Copy-only changes need proportionate checks.

Use `../../workspace/coverage.v1.json` and `../../workspace/coverage.py` to expand
checks for actual account/Region/workload scopes. Missing, stale, wrong-scope,
self-reviewed and unmapped-service cells remain gaps. A complete submitted packet
still needs authenticated host receipts; it never authorizes a write.

## Business, clients and monetization

Use Venture Research for sourced problem/customer evidence and counterevidence;
Venture Finance for pricing assumptions, delivery cost, sensitivity and unit
economics. Product/Growth/Client Delivery coordinate outcome, scope, exclusions,
pilot, proposal, acceptance, handover, support and renewal/exit. Every experiment
needs a measurable hypothesis, budget ceiling and stop condition. Keep forecasts
separate from actuals. Never invent customers, testimonials, revenue or savings.
Publication, outreach, contracts, payments and spending require native owner approval.

Use `../../templates/business/README.md` and the matching blank JSON template for
discovery, offers, pricing scenarios, monetization experiments, handover and case
studies. A filled template is not evidence or approval; retain actual source and
receipt references, with unknown commercial facts explicitly unknown.

## Folder setup

The native owner can open `/api/apps/venture-control/workspace`. It anchors two
folders, `Venture` and `Venture/Conductor`; the work folders are made by the
conductor's first start in each. Preview exact folder IDs and destinations, then
apply that digest. Folders an older version made (Company/Finance, Growth,
Pipeline, Clients, Library, Products) stay with their chats; nothing is renamed,
moved or deleted. Existing ownership, default
agents, hidden state and chat history are preserved. App tokens and internal/agent
callers cannot use the setup action. User-owned Venture-like folders need explicit
ID mounts; no ownership is inferred from a name. Changing folders does not dispatch
agents, expose another app's data or authorize AWS. No automatic migration runs.

The Pipeline, Approvals, Calendar and Library tabs read the person's Business
folder: after the setup, set it as the work folder of the `Venture` chat folder.
It must be a plain folder outside every code repository and outside this app's
folder; the views refuse a link or a junction. They keep no copy of business
data. The only files they write are `approvals.json` beside a draft (the
person's approved and sent marks) and one line in the client's sent log, making the client's
`03-communication/` folder when it is missing.

## Shared-mode source packaging

The kirocrew_apps checkout's `docs/TEAM_MODE_ROLLOUT.md` and
`tools/prepare_team_modes.py` (not part of the installed app) describe build-time projection of the canonical
three-mode contract into existing app candidates. They are not runtime tools,
new app registrations or extra dashboard dependencies. Installed dispatch and
skill availability must still be verified by Core; unavailable means blocked.
