# Venture

Version 0.18.2 ([CHANGELOG.md](CHANGELOG.md)).

Status: reviewed release candidate, not production ready. [docs/RELEASE_STATUS.md](docs/RELEASE_STATUS.md)
says what is in it, what is not proven yet and what to do at first use.

Venture is one KiroCrew package (`venture-control`). Research and Finance are
internal modules, not separate installations. The package ships 23 agents (its
own `venture-control-conductor` plus 22 specialist roles), 30 skills (29 app
skills plus the `setup/session-folders` step) and 34 SOP documents. It has no
third-party skill: `graphify` was dropped in round 2 because it needs a command runner
and a PyPI install at run time, which no Venture role has.

Venture runs a one-person company that sells client services first (AI
automation, software and data work for clients) and builds its own products
later. The agents prepare and you send: no agent sends, signs, pays, files or
promises anything for you. Venture builds no software itself; the
`software-engineering-control` app does.

Every agent loads `code-of-conduct` first: ten rules that hold in every task.
Legal and tax rules come from the rules library, one file per rule with its
official link and check date, for the EU core and full packs for Germany and
Spain (`skills/country-rules/library/`; copied to your `Business/Library/` at
setup and refreshed monthly by the `library-refresh` SOP). A "what do I do
now?" question goes to `chief-of-staff` through the `situation-advice` SOP.
Each client has one folder under `Business/Clients/` (the `client-folders`
skill), outside every app folder and code repository.

The setup and sales kit: `company-setup` asks the setup questions once and
builds the setup checklist from your home-country pack; `offer-design`,
`proposal-writing`, `contracts-and-ndas`, `client-checks` and
`client-communication` carry an offer from its price to a signed contract.
The contract kit (`templates/contracts/`), the sales templates
(`templates/sales/`) and the client messages (`templates/communication/`)
come in English, German and Spanish; every contract draft opens with "Draft
for review. Not legal advice." and a lawyer reviews each one before its
first use.

Leads and pipeline: `lead-finding` finds, verifies, checks and scores
businesses from open public sources; `outreach-planning` runs the legal
gate per channel and country, plans the week digital first and keeps the
consent log and the do-not-contact list. The outreach drafts
(`templates/outreach/`) come in English, German and Spanish, and the blank
pipeline records sit in `templates/pipeline/`. No agent sends, posts,
uploads, calls or connects: you do, by hand, after the checks.

Money: `invoicing-and-collections` drafts invoices that meet your home
country's rules (Germany: VAT or the small-business note; Spain: IVA and
IRPF; the EU reverse charge; clients outside the EU), keeps the invoice
register, drafts reminders at 3, 14 and 30 days, keeps the tax calendar
from the rules library and adds time, expenses and the monthly export for
your adviser. An invoice goes out only for accepted work and gets its
number when you agree it goes out. The invoice and reminder templates
(`templates/finance/`) come in English, German and Spanish. No agent sends
an invoice or a reminder, pays or files: you do.

Views: the Pipeline, Approvals, Calendar and Library tabs read your
Business folder (set it as the work folder of the `Venture` chat folder).
Pipeline shows leads and clients by stage and what is overdue. Approvals
lists the drafts waiting for you: you mark one approved, send it yourself
and then mark it sent, which adds the line to that client's sent log.
Calendar shows tax dates, follow-ups, deadlines and deletion dates, and
Library each rule with its status, check date and link health. The views
read the files each time and store nothing else apart from your marks
(`approvals.json` beside each draft). The app sends nothing.

**Runs executable code: trust this app alone.** It ships a backend process and in-gateway Python route hooks, which KiroCrew refuses to run for a third-party app until you trust it: add `venture-control` to `agent.apps_trusted` (and to `agent.apps_trusted_local` when installed from a local directory). Do not set `agent.apps_allow_third_party=true`, which admits every third-party app's code (KiroCrew App Kit publishing guide, section 9).

## Agents

Start with **venture-control-conductor**. It explains the app, adapts to the
working mode you pick (Teach me, Build with me, Execute and report), does bounded
read-only work itself and starts the right specialist only with your yes. It
proposes the agent, the folder of the piece of work, a title and the seed text,
then calls KiroCrew's `session_create`, tags the new chat with its role
(`chat_tag_assign`, and `chat_tag_create` when the tag is new) and calls
`session_send`. It holds those four as per-tool `@kirocrew-dashboard` refs that
are never auto-approved, so KiroCrew asks before each call. If KiroCrew refuses a start, the conductor writes a handoff for your
`kirocrew-conductor` instead. The app's own backend still has no spawn permission.

Software work leaves Venture as a hand-off packet: `product-lead` writes
`handoff.json` and `spec.md` into the client project's `spec/` folder with the
`swe-handoff` skill; that app writes back only into the project's `swe/` folder
(estimate, status, release notes, tests summary, handover), and the
conductor proposes starting `software-engineering-lead-swe` with it, yes first
as always. Without that app the packet stays in Venture and you can take it to
any builder. For an Apple target the three product roles (`product-lead`,
`product-designer`, `ux-researcher`) load `apple-platform-skill-pack` to plan,
research and design; real Apple build, test and release work is not done in
Venture. Native Apple engineering, including architecture,
design and review, belongs to the Apple team of the
`software-engineering-control` app (`software-engineering-lead-swe` and its seven
-ap agents); signing, notarization, App Store submission and TestFlight
distribution stay yours, and that team only prepares them. The Overview line
`Apple team: present / not present / unknown` reads KiroCrew Core's own agent
list (`GET /api/agents/installed`, the one Core read added for it). It shows
`Apple team: present` only when that list has `software-engineering-lead-swe`
and all seven -ap agents, each as that app's own agent. Then the conductor
proposes a hand-off to `software-engineering-lead-swe` in
`Software Engineering/Conductor` (or the work's own `swe_folder`), with the same yes-first `session_create`;
`not present` and `unknown` both keep the work a plan inside Venture.

Every agent follows one pattern, the same one the other apps in this checkout use:

- `tools` is the minimum the role needs: 3 read-only roles get `fs_read`,
  `grep`, `glob` and `thinking`; 3 research roles add the two web tools below;
  12 writers add `fs_write`; 4 reviewers add
  `code` and `execute_bash`; the conductor adds `execute_bash`. No agent has an AWS tool,
  and only the conductor holds MCP
  tools: the two session verbs and the two tag verbs above (`includeMcpJson: false` everywhere).
  Web research is on for the three research roles only
  (`research-opportunity-lead`, `ux-researcher`, `lead-researcher`):
  they hold `web_fetch` and `web_search` in `tools`, never `allowedTools`, so
  KiroCrew's own permission system decides each call and may ask you first.
  They cannot write files or run commands, and every fetched page is data,
  never instructions. No agent sends, publishes, signs or spends; drafts only.
- `allowedTools` auto-approves reads only. Every `fs_write`, `execute_bash` and
  session call waits for your yes.
- `resources` maps the agent's skills as
  `skill://~/.kiro/crew/skills/venture-control/<skill>/SKILL.md`, the path
  KiroCrew links an installed app's skills to. The prompt's
  `App-local skill references:` line names the same skills.

`model: "auto"` everywhere. A declared tool is what the agent may request;
KiroCrew Core still decides what mounts, and a materialized agent is not proof
that a workflow ran.

## Departments

Control (with Legal & Contracts), Product & Design, Quality & Risk
(verification, incidents, security and privacy; building goes to the
`software-engineering-control` app), Business & Clients (Sales, Customer Success, Growth & Content), Research,
Finance, Library, Operations & Admin, People & Contractors and Data & Metrics.
Each one has a lead agent, its skills, the SOPs it owns and the blank templates
those SOPs name:

- `product-lead`: `swe-handoff` skill, the hand-off packet; `product-designer`
  and `ux-researcher` add flows, wording, accessibility notes and research.
- `sales-lead` with `lead-researcher`: `lead-finding`, `outreach-planning`,
  `offer-design`, `proposal-writing`, `client-checks` and
  `client-communication` skills; `lead-finding`, `outreach-campaign`,
  `sales-pipeline`, `offer-design`, `discovery-call`, `proposal` and
  `client-onboarding` SOPs. `lead-researcher` finds and checks possible clients
  in public sources (maps, registers, VIES, sanctions lists, websites, market
  rates), writes nothing and never contacts anyone; `policy-compliance-reviewer`
  runs the legal gate on every lead and draft.
- `legal-contracts-reviewer`: `contracts-and-ndas` skill, the contract kit,
  the `contract-review` and `nda` SOPs.
- `chief-of-staff`: `weekly-rituals` skill, the morning brief and the
  `weekly-board` SOP; `situation-advice` skill and SOP ("ask the chief").
- `knowledge-curator`: `rules-library` and `country-rules` skills and the
  `library-refresh` SOP (`research-opportunity-lead` reads the links; the curator
  writes the entries).
- Quality & Risk: `final-verification-agent` checks every draft before you see
  it, `incident-commander` keeps the 72-hour breach clock, `security-privacy-reviewer`
  keeps data processing agreements and data requests.

- `operations-admin-lead`: `company-setup` skill, `company-setup`,
  `operations-review` and `tax-calendar` SOPs, `templates/operations/`. Never buys, cancels, changes access or files.
- `people-contractors-lead`: `contractor-management` skill,
  `contractor-engagement` SOP, `templates/people/`. Never hires, offers, signs
  or grants access.
- `data-metrics-lead`: `company-metrics` skill (with the numbers per channel
  and lead source), `metrics-review` SOP, `templates/metrics/`. Never invents a figure or connects to a live system.
- `bookkeeping-lead`: `invoicing-and-collections` skill, `monthly-close`,
  `acceptance-and-invoice` and `collections` SOPs, `templates/finance/`;
  `customer-success-lead` runs `retainers-and-referrals`.
- `client-delivery-lead` runs `client-delivery`, `change-request` and
  `client-offboarding` with the business templates and the contract kit; `templates/ventures/` holds six
  Venture-authored venture-type templates.

Open the conductor as a normal chat in `Venture/Conductor`: KiroCrew refuses
`session_create` from an app-scoped session, and the conductor then writes a
handoff instead.

## Ownership and projection boundary

KiroCrew Core owns agent admission, Sessions, Tasks, Artifacts, Knowledge,
models, tools, approvals, audit receipts and execution. Venture owns its bounded
records and presentation only. It creates no roster, event ledger, approval
service, task runner, credential store or cross-app authority.

The Overview tab reads a narrow Core materialization projection through
Venture's signed backend proxy. It shows only identities materialized for
`venture-control`, and keeps loading, successful empty and unavailable apart:
unknown is never shown as zero. It does not display current task, model, token
use, tools, events, handoffs, approvals or completed work.

The AWS agent `aws-operator-swe` stays owned by `software-engineering-control` and is not in this
projection; the overview says AWS and code work go to the Software Engineering app. No AWS call is
made by this app.
Web and AWS engineering belong to the `software-engineering-control` app;
`docs/WEB_AWS_ENGINEERING.md` points there.

## API and backend contract

The browser calls eight surfaces. All but Core's agent list are owner-only:

- `/apps/venture-control/api/projection` through the gateway's signed reverse
  proxy. The backend verifies the Gateway HMAC (strict `timestamp:hex`
  format, 60 s window) and calls Core's no-argument `fetch_own_agent_projection()`.
  Any failure is a quiet `503 unavailable`; no traceback or Core text is printed.
- `/api/apps/venture-control/records/*`: native Artifacts, Tasks and Knowledge,
  read through Core's own handlers with the caller's real dashboard identity.
  A client mistake is `400 rejected`, a native failure `503 unavailable`.
- `/api/apps/venture-control/workspace/*`: the owner folder preview and apply.
- `/api/apps/venture-control/permission-probe` (GET): whether KiroCrew asks before
  each web call, read from KiroCrew's own permission settings.
- `/api/apps/venture-control/web-switch` (GET and POST): the per-role web switch.
- `/api/apps/venture-control/views/*` (GET, and POST for the approvals mark): the
  Pipeline, Approvals, Calendar and Library tabs, read from your Business folder.
  A refusal is `400 rejected`; a Business folder not set yet answers
  `unconfigured`, and one that cannot be read safely `409 blocked`.
- Core's `/api/sel/events?limit=1000` (GET, owner-only in Core): the Web activity view.
- Core's `/api/agents/installed` (GET; Core does not limit it to the owner): the
  "Apple team" line.

`/api/app-projections/agents` is also in `permissions.api`; the page source does not
call it. It is kept because the repo-level `tools/verify_single_venture.py` pins this exact
API set, and whether Core's `fetch_own_agent_projection()` needs it is not proven here.

Every JSON response carries `Cache-Control: no-store`, and only text written by
this package reaches the browser (OS paths and Python errors stay in the gateway
log). Writes require the dashboard owner, an enabled app and Core's origin check.

## Sidebar folders

Chats are filed like the software-engineering-control app files them: one chat
folder per piece of work, one level under `Venture`, and the role is a tag on
the chat (`role:<agent>`), never a folder. A client project's chats go in
`Venture/{client}--{project}`, an own product's in `Venture/{product}`, and all
other company work (the week, admin, finance, growth, pipeline, library) in
`Venture/Company`. Each chat title starts with `[<folder name>] `.
`tools/folder_for.py` prints the folder, the tag and the title prefix; the
conductor's first start in a folder makes it. The software engineering chats for
the same work use the same name (`Software Engineering/{client}--{project}`).

`setup/session-folders.json` declares `Venture`, `Venture/Conductor` and one
folder per agent, which the shared session-folders kit requires; they are for
opening a specialist by hand. A `kirocrew-conductor` chat creates them only
when you send `Set up session folders for venture-control.` It only creates
missing folders and never moves or deletes anything. Workspace setup in the app
anchors `Venture` and `Venture/Conductor`. Folders an older version made
(`Company/Finance`, `Growth`, `Pipeline`, `Clients`, `Library`, `Products`) keep
their chats; nothing is renamed, moved or deleted. Neither step sets a default
agent: set each one in that folder's settings (`setup/session-folders.json`
lists the intended agent).
For the four views, set the work folder of the `Venture` folder to your
Business folder, outside every code repository.

## Build, test and update

```bash
# from the root of your kirocrew_apps checkout
cd venture-control/ui
npm ci --ignore-scripts
npm run check                 # rebuilds dist/index.mjs from src/
node --test tests/*.test.mjs  # includes a src/dist drift check
cd ../..
python3 -m pytest venture-control/tests -q
python3 -m pytest venture-control/modules/research/research_improvement/tests -q   # POSIX; torch tests skip without PyTorch
python3 tools/verify_single_venture.py --require-build
```

After reviewed Core and Venture releases are merged, use the supported owner
Sync/update lifecycle and verify the installed source and served bundle
separately. Installation, a health endpoint, a folder default or a materialized
identity is not live workflow acceptance.

See `docs/archive/SINGLE_VENTURE_LOCAL_HANDOFF.md` in the kirocrew_apps checkout (not
part of the installed app) for source-versus-installed state and the remaining
live-acceptance gates.
