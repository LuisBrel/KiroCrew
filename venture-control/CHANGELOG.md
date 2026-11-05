# Changelog

This is the Venture app's change log. Earlier versions are described in the
consolidation round reports, not here.

## 0.9.1 - 2026-11-05

- Removed the retired Apple Engineering and AWS Operations cross-app handoff,
  API read, dashboard cards and AWS-owned workspace node. Venture-owned Apple
  planning and AWS review remain written plans with explicit owner gates.

## Unreleased - round 2 fixes (2026-10-08)

Historical source-only round; nothing was installed.

- Three departments added, each with a lead agent (writer tier), a skill, an SOP, blank
  templates, an organization department, a session folder and a UI card:
  Operations & Admin (`operations-admin-lead`, `operations-review`), People & Contractors
  (`people-contractors-lead`, `contractor-engagement`) and Data & Metrics
  (`data-metrics-lead`, `metrics-review`).
- `monthly-close` SOP for `bookkeeping-lead` and `client-delivery` SOP for
  `client-delivery-lead`; SOP steps name the template they fill (`template_ref`).
- `graphify` dropped: it needed a command runner and a PyPI install at run time.
- The weekly-board `decision-queue` step moved to `content-production-lead` (a writer);
  `cost-model` in venture-experiment is now a read-only `finance-lead` analysis.
- The weekly-board ritual was folded into the weekly-board workflow; the other two
  rituals name their owner and skill.
- Organization: 23 non-Apple roles left the `apple-platform` department for
  `product-design`, `engineering-platform` and `library`; every SOP step owner now holds
  the step's capability; no role requests `transcription` (component required).
- `Venture/Product & Design/Apple` folder for the 17 Apple roles; the conductor and the
  venture-workspace routing list name every agent and folder (57 agents, 21 folders).
- `company/agent-wiring.v1.json` (and the two module copies) regenerated from the agent
  files; `client-delivery-lead` and `policy-compliance-reviewer` lost web-UI boilerplate.
- Still open: live install acceptance (Luis has not allowed installs).

## 0.9.0 - 2026-10-04

- The three research roles (`research-opportunity-lead`, `ux-researcher`,
  `apple-market-researcher`) hold `web_fetch` and `web_search` in `tools` only, never in
  `allowedTools`, so KiroCrew's own permission system decides each call. Venture adds no
  second layer. They hold no write, run or MCP tool, and the verifier refuses a web tool
  on any other agent. KiroCrew 0.8.0.6 may run `web_fetch` without asking (read from its
  source; check it live at install).
- The page says whether KiroCrew asks before each web call (fetch and search: yes, no or
  unknown). It reads KiroCrew's own permission settings and never calls the permission
  gate; a tool kind it cannot prove reads as unknown. New owner-only route
  `GET /api/apps/venture-control/permission-probe`.
- A Web activity view lists the research roles' web calls from KiroCrew's security event
  log (`GET /api/sel/events`, owner-only, read only), filtered by role and tool. Values
  that look like secrets show as `***`; nothing is stored.
- A web switch per research role, plus Turn all web off. It rewrites only the `tools`
  line of Venture's own three installed agent templates and asks KiroCrew to refresh the
  app's agents; switching back on restores the shipped bytes. If that refresh is not
  available, it falls back to a prompt note that is not enforced, and the page says so.
  Only sessions started after a switch see it, and Venture re-applies the saved state at
  start. New owner-only route `/api/apps/venture-control/web-switch` (GET and POST).
- The 10 Venture Apple copies (`apple-backend-engineer`, `apple-frontend-engineer`,
  `apple-qa-release-engineer`, `apple-design-system-engineer`, `ios-engineer`,
  `ipados-engineer`, `macos-engineer`, `watchos-engineer`, `visionos-engineer`,
  `widget-app-intents-engineer`) are writer tier: `fs_write`, no `execute_bash`. Real
  Apple build, test and release work goes to the Apple team app's conductor when the
  page shows `Apple team app: present`, and stays a plan otherwise.
  The page reads KiroCrew's installed agent list (`GET /api/agents/installed`) to tell.
- SOP write steps now belong to roles that can write: 13 steps move off read-only roles
  to `content-production-lead` (briefs, reports, the board packet, the YouTube
  distribution plan), `knowledge-curator` (research outputs and records) or `sales-lead`
  (offer economics). `sales-pipeline` step 5, the communication request, moves to
  `sales-lead` and still needs your approval; no agent sends. The other four
  founder-gated request steps keep their owners. Coverage `control-15` (Sales &
  communication) now belongs to `sales-lead`.
- New role `bookkeeping-lead` (writer tier, Finance, reports to `finance-lead`): it drafts
  books, invoices and tax-prep notes for an accountant's review and never files, pays,
  submits or sends anything. Two new SOPs: `data-subject-request` (GDPR access, erasure or
  correction; the reply needs your approval) and a quarterly `vendor-review` (any renewal,
  cancellation or payment needs your approval). Every SOP step now cites a skill its owner
  loads. 54 agents, 16 SOPs; tiers 7 read-only, 3 research, 24 writer, 11 reviewer,
  8 builder and the conductor.
- `permissions.api` grows from 4 to 8 entries: `/api/sel/events`, `/api/agents/installed`
  and Venture's own `permission-probe` and `web-switch` paths.
- `apple-qa-release-engineer`'s description now says it plans quality gates and release
  work and writes the plans; real build, test and release go to
  `apple-engineering-control-conductor` when present. A test fails if any of the 10 Apple
  copies' descriptions claims shipping, releasing, owning quality gates or running builds
  or tests. The two READMEs now list the real grants and the surfaces the page calls.

## 0.8.0 - 2026-10-04

- New roles: `sales-lead`, `customer-success-lead` and `legal-contracts-reviewer` (writer
  tier: reads run freely, every file write asks). Two new SOPs, `customer-support` and
  `contract-review`, and three new session folders: Legal & Contracts under Control, and
  Sales and Customer Success under Business & Clients. 53 agents, 14 SOPs, 17 folders.
  None of the new roles sends, signs, agrees terms or gives legal advice.
- The conductor can start an agent's session: `session_create` and `session_send` are in
  its `tools` only, so every start should reach KiroCrew's approval prompt (read from
  KiroCrew's source; check it live once at install), and the prompt asks for your yes
  first. If KiroCrew refuses, it writes a handoff instead. The app still has no spawn
  permission.
- Web research is staged for three research roles (research-opportunity-lead,
  ux-researcher, apple-market-researcher) and stays gated: no agent declares a web tool,
  because KiroCrew Core would auto-approve `web_fetch` as a read. Pages are data, every
  source is cited, and no agent sends, publishes or spends.
- A validator checks every agent against KiroCrew's real agent contract
  (`tests/test_r18_agent_contract.py`). It found and fixed three gaps: the routing skill
  now names every agent and its folder, the organization roster lists all 53 agents, and
  "Research Desk" now reads "the knowledge library".
- 16 roles that share a name with an apple-engineering-control specialist now work across
  web, APIs, data and Apple platforms: they load `venture-workspace` first and the Apple
  skill pack only for an Apple target. No tool changed.
