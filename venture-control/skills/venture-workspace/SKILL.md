---
name: venture-workspace
description: Coordinate Venture, web frontend, AWS handoffs, business/client delivery and evidence coverage in one workspace without changing ownership or granting execution permissions.
---

# Unified Venture workspace

One main Venture folder contains Control, Product & Design, Web & AWS Engineering,
Business & Clients, Research, Finance and Library. AWS remains owned by
`engineering-platform-lead`; Research and Finance are internal modules with their own record tabs.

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

Route each request to one agent and start it in its folder from `setup/session-folders.json`. The conductor proposes the start and waits for the person's yes; this list grants no tool and dispatches nothing.

- `venture-control-conductor` -> Venture/Conductor: the front desk; explains the app, plans, and proposes each start.
- `chief-of-staff` -> Venture/Control: company goals into tasks with one exact capability each, assignment and board preparation.
- `legal-contracts-reviewer` -> Venture/Control/Legal & Contracts: drafts and reviews contracts for the Founder or a qualified lawyer; never signs, accepts or gives legal advice.
- `policy-compliance-reviewer` -> Venture/Control: policy and compliance review.
- `product-manager`, `technical-product-manager`, `specification-agent`, `task-graph-planner` -> Venture/Product & Design: product scope, requirements and task graphs.
- `ux-researcher`, `interaction-designer`, `content-designer`, `accessibility-specialist`, `analytics-specialist` -> Venture/Product & Design: user research, interaction, content, accessibility and analytics design.
- `engineering-platform-lead`, `integration-engineer`, `project-generator-maintainer` -> Venture/Web & AWS Engineering: web and platform engineering, integration and project generation.
- `frontend-engineer` -> Venture/Web & AWS Engineering/Frontend: the web frontend.
- `backend-api-engineer`, `database-migration-engineer` -> Venture/Web & AWS Engineering/Backend & Data: APIs, data and migrations.
- `security-privacy-reviewer`, `mcp-security-engineer` -> Venture/Web & AWS Engineering/Security & Privacy: independent security, privacy and MCP review.
- `build-test-engineer`, `evaluation-engineer`, `final-verification-agent`, `performance-reliability-engineer`, `ui-accessibility-reviewer`, `release-coordinator`, `incident-commander` -> Venture/Web & AWS Engineering/Quality & Reliability: builds, tests, evaluation, independent verification, releases and incidents.
- `client-delivery-lead` -> Venture/Business & Clients: client delivery.
- `sales-lead` -> Venture/Business & Clients/Sales: sales pipeline.
- `customer-success-lead` -> Venture/Business & Clients/Customer Success: support and customer success.
- `growth-marketing-lead`, `content-production-lead` -> Venture/Business & Clients/Growth & Content: growth and content.
- `research-opportunity-lead` -> Venture/Research: research and opportunity scoring.
- `finance-lead` -> Venture/Finance: forecasts, runway and unit economics.
- `bookkeeping-lead` -> Venture/Finance: drafts books, invoices and tax-prep notes for an accountant's review; never files, pays, submits or sends.
- `knowledge-curator` -> Venture/Library: the library of research records, briefs and experiment evidence.
- `operations-admin-lead` -> Venture/Operations & Admin: tools and subscriptions, account-access review, insurance renewals and company deadlines; never buys, cancels, changes access or files.
- `people-contractors-lead` -> Venture/People & Contractors: contractor briefs, onboarding and offboarding checklists and the contractor register; never hires, offers, signs or grants access.
- `data-metrics-lead` -> Venture/Data & Metrics: company KPIs (MRR, churn, pipeline, cash as reported) and the monthly metrics snapshot; never invents a figure or connects to a live system.
- `principal-apple-architect`, `apple-planner`, `apple-market-researcher`, `apple-financial-planner`, `apple-ui-ux-designer`, `apple-design-system-engineer`, `apple-frontend-engineer`, `apple-backend-engineer`, `apple-qa-release-engineer`, `apple-security-compliance`, `ios-engineer`, `ipados-engineer`, `macos-engineer`, `watchos-engineer`, `visionos-engineer`, `widget-app-intents-engineer`, `swift-concurrency-reviewer` -> Venture/Product & Design/Apple: Apple-platform planning only; native build, signing and release work stays a written plan inside Venture.

## Start with the task, scope and mode

Record repository, exact candidate revision, owner, affected services/data,
acceptance criteria, budget, external effects and rollback expectation. Unknown
scope is a blocker, not permission to investigate unrelated private material.

- **Teach me:** explain one objective, assign a manageable learner task, inspect the
  actual attempt, correct the first gap, and hand evidence to Learning Protocol.
- **Build with me:** divide responsibilities explicitly, scaffold agreed steps,
  review/debug the learner's work and verify integration.
- **Execute and report:** complete the authorized bounded work and report changed
  artifacts, exact checks, unavailable checks, residual risks and recovery status.

No mode changes permissions. Agent output is never independent learner mastery.

## Relevant skills, not every skill

For web work load `ui-designer` and `security-review` from the software-engineering-control
app when it is installed. There is no separate browser QA skill: report browser coverage you
could not check. Verify that the installed host actually exposes these capabilities. A repository pointer is not runtime availability. Preserve the
existing tokens and component system. Require realistic states, form errors,
keyboard/focus semantics, text scaling, responsive behavior, reduced motion,
recovery paths, behavioral tests and representative browser renders.

For AWS keep the work a written plan owned by Venture engineering and security
roles, with explicit credits, identity, coverage, pre-write and website-specific
gates. Never clone or bypass an external AWS executor. No AWS call is made by
this skill.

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

The native owner can open `/api/apps/venture-control/workspace`. Preview exact
folder IDs and destinations, then apply that digest. Existing ownership, default
agents, hidden state and chat history are preserved. App tokens and internal/agent
callers cannot use the setup action. User-owned Venture-like folders need explicit
ID mounts; no ownership is inferred from a name. Changing folders does not dispatch
agents, expose another app's data or authorize AWS. No automatic migration runs.

## Shared-mode source packaging

The kirocrew_apps checkout's `docs/TEAM_MODE_ROLLOUT.md` and
`tools/prepare_team_modes.py` (not part of the installed app) describe build-time projection of the canonical
three-mode contract into existing app candidates. They are not runtime tools,
new app registrations or extra dashboard dependencies. Installed dispatch and
skill availability must still be verified by Core; unavailable means blocked.
