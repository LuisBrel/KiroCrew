# Changelog

This is the Venture app's change log. Earlier versions are described in the
consolidation round reports, not here.

## 0.18.2 - 2026-11-08

Source only; nothing was installed.

- `platform.os` is declared: `macos`, `linux` and `windows`. Without it the App Kit default is macOS and Linux, and
  the owner's gateway runs on Windows. The Python suites run on Windows. The optional research-improvement experiment
  scripts under `modules/research/research_improvement/` still need POSIX file locks and do not run on Windows.
- `permissions.mcpTools` now names the conductor's four host verbs: `chat_tag_assign`, `chat_tag_create`,
  `session_create` and `session_send`. KiroCrew 0.12.0.9 (read in its source) turns this list into an allow-list for
  every agent of the app: each host-managed tool it does not name is withheld, and an empty list withholds nothing.
  So 0.18.1 left every host tool (artifacts, cron jobs, background agents, computer use, messages and the rest)
  reachable by all 23 agents. The names are bare on purpose: KiroCrew matches the bare tool name, so an
  `@kirocrew-dashboard/...` spelling would match nothing and withhold the conductor's own four verbs too.
- `permissions.network` is `true`: `lead-researcher`, `ux-researcher` and `research-opportunity-lead` hold
  `web_fetch` and `web_search`, on at install (the owner's web switch turns them off). The backend and the page make
  no outbound call; KiroCrew does not enforce this field. The overview footer now says "This page: no outbound
  calls" instead of "External network: disabled".
- The text that told agents to keep work in native Tasks and Artifacts now matches: the conductor prompt says
  Venture's saved work lives in the Business folder and the person saves any artifact; the `venture-workspace`
  skill's `native-work` reference opens with what Venture agents cannot call; the research document template's
  revision note says the person saves the artifact (one ledger row in `company/single-package-migration.v1.json`).
  The conductor's fingerprint in `company/suite-display-index.v2.json` is re-pinned. The root README and
  `docs/kirocrew-app-kit/LOCAL_NOTES.md` (outside this folder) now describe `mcpTools` as enforced.
- The Venture page is reworked. No route, permission or backend changed, and the tab names stay.
  - Overview & agents: the Agents and Blueprints views are now one Team view, grouped by department, with readable
    names and an installed, not installed or unknown badge for each agent. The status line reads "N of 23 Venture
    agents installed" (amber while some are missing); the four cards count installed agents, research web access,
    the Apple team and staffed departments; a "Good to know" card replaces the AWS and "does not expose" cards.
    Department colours are inline, because the host stylesheet has no palette classes for them.
  - Pipeline, Approvals, Calendar and Library use the host's `Badge`. When the Business folder is missing or
    blocked they show three setup steps and a button that opens Workspace setup.
  - The tab bar is a tab list: the arrow keys, Home and End move between tabs, and a screen reader hears which tab
    is selected.
  - Research announces an invalid name as an alert, the Knowledge list shows how many entries there are in all and
    which page you are on, and the copy says agents cannot save artifacts. Finance shows the result with aligned
    figures and the runway in months. Tasks & Artifacts has a lane hint and a Clear button; the artifact table drops
    the Source column and shows readable dates. Workspace setup is a five-step checklist with live checks (agents
    installed, Business folder found), and its folder-plan link opens in a new tab. The tab panel can take the
    keyboard focus, so Tab moves from the tab list into the page.
  - Every class name the page uses exists in the host's built stylesheet; the page was checked in light and dark,
    at 1280 and 390 pixels wide, with no outbound request.
  - `ui/dist/index.mjs` rebuilt from source with esbuild 0.24.2 (the lockfile's version).
- Tests and `tools/verify_single_venture.py` pin the new values; the verifier also checks that `mcpTools` equals the
  host verbs the agent files name. `tests/test_v0182_manifest.py` is the newest release test (version, counts and
  the three fixes); `tests/test_v0181_retired_learning.py` keeps its 0.18.1 checks. `tests/test_v0170_views.py`
  reads the tab labels as the new source spaces them.
- `docs/RELEASE_STATUS.md` is updated for 0.18.2.

## 0.18.1 - 2026-11-08

Source only; nothing was installed.

- Learning Protocol is gone from the shipped text. It lived in the learning-hub app, which was retired and removed
  from this repository on 2026-11-08 (it was never installed), so Venture named an owner that no longer exists.
  The Teach me line of ten agents now says to record learner evidence only as a proposal the learner confirms,
  never self-awarding mastery. `research-opportunity-lead`, the `venture-workspace` skill and its `native-work`
  reference, the research document template, the research-improvement README and the offline preview say the
  learner owns or confirms learner evidence. No tool, permission, agent or skill changed.
- `company/single-package-migration.v1.json`: one edit row each for `research-opportunity-lead`, the
  research-improvement README and the research document template, so each file's newest row is the file today.
- `docs/RELEASE_STATUS.md` (new, linked from the README): this version is a reviewed release candidate, not
  production ready; what is in it, what is not proven yet, the first-use steps and what the zip holds.
- `tests/test_r20_web_switch.py`: `lead-researcher` and `research-opportunity-lead` re-pinned (prompt text only).
- `tests/test_v0181_retired_learning.py` is the newest release test: it pins the version and the counts and finds
  no Learning Protocol or learning-hub mention in the shipped files. `tests/test_v0180_tags.py` keeps its
  0.18.0 checks.

## 0.18.0 - 2026-11-08

Source only; nothing was installed.

- Chat folders (PLAN 17): Venture now files chats the way Software Engineering does, with tags instead of a tree
  of area folders. A chat sits in the folder of its piece of work, one level under `Venture`:
  `Venture/<client>--<project>` for a client project, `Venture/<product>` for an own product and `Venture/Company`
  for all other company work (the week, admin, finance, growth, pipeline, library). Two hyphens join client and
  project: a slug never holds two in a row, so no two pieces of work share a name. The role is a tag,
  `role:<agent>`, and the chat title starts with `[<folder name>] `.
- `tools/folder_for.py` now takes `--agent` (the role for the tag, refused when the agent has no declared folder)
  and `--company`, refuses the names of the old area folders (Clients, Products, Growth, Pipeline, Library,
  Finance, Research, Control), and still only prints: the folder, the tag, the title prefix, the Business folder
  and, for a client project or a product, the Software Engineering folder (`Software Engineering/<name>/Conductor`,
  the same name). `--self-test` runs its own checks.
- Conductor: `@kirocrew-dashboard/chat_tag_create` and `chat_tag_assign` join `tools` (not `allowedTools`, so
  KiroCrew asks before each call, as for the session verbs). A start has five steps: folder_for, session_create,
  the tag (create it when it is missing, then assign it by id), session_send, report. A failed tag call does not
  undo the start. A web or Apple hand-off goes to the Software Engineering folder that folder_for prints, and its
  seed names the project for `--project`; a conductor chat gets no role tag.
- `setup/session-folders.json`: `Venture`, `Venture/Conductor` and one folder per agent (`Venture/<agent>`), 24
  in all, the shared session-folders kit's rule for an app with 38 agents or fewer. The kit's check passes now
  (the 0.17.0 open item). These folders are made only when you ask.
- Workspace layout: two nodes, `Venture` and `Venture/Conductor`, both defaulting to the conductor (was eight area
  nodes). The planner requires `venture` and `conductor`; a retired module's folder (venture-research,
  venture-finance) can no longer be anchored, because no node belongs to a module any more.
- An install keeps its old folders and their chats; nothing is renamed, moved or deleted. `data/roster.v1.json`
  records the eight 0.18.0 folder moves and the new folder rule.
- Skills: `venture-control` and `venture-workspace` describe the tags and the five start steps; `client-folders`
  1.2.0 names a client project's chat folder; `swe-handoff` 1.2.0 sets `swe_project` to the name folder_for
  prints and files the SWE chat in its `swe_folder`. The README, the workspace README, the setup page, the preview
  and `docs/WEB_AWS_ENGINEERING.md` follow.
- Pins: the conductor's tools and SHA-256 in `company/agent-wiring.v1.json`, `suite-display-index.v2.json` and
  `workspace-extension.v1.json`; `tools/verify_single_venture.py` and the repository's `tests/test_cross_app.py`
  allow the two tag refs for the conductor only.
- Tests: the folder and layout pins follow the package (team lines without a folder, `Venture/<agent>` folders,
  the two-node layout, anchors and mounts on `conductor`); the legacy-module anchor case now expects the refusal.
- Counts unchanged: 23 agents, 30 skills, 34 SOPs.
- UI: `ui/dist/index.mjs` is rebuilt for 0.18.0.
- Review (review-v0180, read-only): the old area names, the client-project separator, the swe-handoff naming and
  the limits of the tag step were fixed after it.
- Chain review (0.11.0 to 0.17.0, six read-only reviewers, no blocker); fixed here:
  - A lead keeps its discovery notes, proposals, NDA drafts and sent log in `Business/Pipeline/leads/{slug}/`
    until it is won. client-onboarding runs on the win, before the first contract for work, and moves that
    folder as it is into `01-sales/lead/` (discovery-call, proposal, nda, client-onboarding, sales-pipeline,
    client-folders, client-checks, lead-finding, proposal-writing, contracts-and-ndas). A lead never contacted is
    deleted 6 months after its record was created, and an objection no longer cuts the lead record outside the
    Founder-gated deletion.
  - `client_share` in `client.json` is the client's share of business income over 12 months (company-metrics).
  - The 7 library entries nobody has read (`checked: null`) have status `pending`; knowledge-curator's prompt,
    rules-library and country-rules state the same rule. An erasure request also gets a do-not-contact entry.
  - Follow-ups go only by letter or on a route with a logged consent or a client record, never after a
    connection note. Reminder 3 takes interest and compensation from the law the contract chose (the home
    country's by default). A yes on a call becomes a consent only through the double opt-in click. Smaller
    wording fixes: the proof for an email to someone who wrote first or came by a warm introduction, the 8 and
    10 hour flags, the section 19 VAT row, the modelo 100 dates, four `template_ref` notes, the TRADE exception.
  - The Approvals view checks the sent log before it writes the mark, so a refused line leaves the draft
    approved; the docs say it may make a client's `03-communication/` folder.
  - lead-researcher's Web paragraph drops the drafting clause (it never drafts to a lead) and says the Founder;
    its SHA-256 is re-pinned, as is knowledge-curator's.
  - The delta review of these fixes (one should-fix, six nits) is fixed too: the proposal template and the sales,
    contracts and communication template READMEs name the lead folder `Business/Pipeline/leads/{slug}/`; a lead's
    sent-log line comes from the SOP's sent record, since the Approvals view adds lines for clients only; the
    outreach gate check reads the wrote-first or warm-introduction proof in the lead's folder; the `eu-late-payment`
    figure says its entry is pending.
  - Tests: `tests/test_v0180_chain_review.py` (new) pins the rules above; the parked youtube publish-request
    keeps its Founder gate; the retired-name scan covers the 0.13.0 names; each software engineering duty owner
    exists and loads its skill; the method words of the two moved duties are in the software engineering skills
    (that app's `ai-evaluation` and `integrations` gained them).
  - Kept as they are, for Luis to see: the situation-advice decision record stays with content-production-lead,
    which already writes the board packet and the decision queue for chief-of-staff (no write tool); the AWS
    read-only review checks stay with aws-operator-swe; `approvals.json` is protected by the prompts only (a deny
    rule is a separate decision). Skill versions are unchanged, since none of these releases is installed yet.
- Library link check (PLAN 15.2 item 5), run on the 0.17.0 tip and not repeated: 54 entries, 78 links, 74 answered
  200; the 3 deutsche-rentenversicherung.de links failed Python's certificate check and answered when read one by
  one on 2026-11-08; 1 dead explainer domain was removed from `de-marketing`; the 7 `checked: null` entries have no
  official or explainer link; 5 of them have `to_verify` links, which are leads for the next refresh and were not
  among the 78 (the check read official and explainer links only).
- Not checked yet: tags on a real dashboard (create, assign and the sidebar filter).

## 0.17.0 - 2026-11-08

Source only; nothing was installed.

- Views (PLAN 13.6): four new tabs read the files of your Business folder (the work folder of the `Venture` chat
  folder) each time they open, and keep no copy: plain files first.
- Pipeline: leads by stage from `Pipeline/leads/`, each client by stage (onboarded, delivered, invoiced, paid) and
  what is overdue (lead tasks, project target dates, open invoices).
- Approvals: every draft waiting for you (a Markdown file whose first line starts `Draft.`). You mark it approved,
  send it yourself, then mark it sent with the channel; a client draft marked sent adds one line to that client's
  `03-communication/sent-log.md`. The marks sit in `approvals.json` beside the draft, bound to the draft's SHA-256,
  so a draft changed after its approval must be approved again.
- Calendar: tax and compliance dates, lead follow-ups, project deadlines, invoice due dates and deletion dates, for
  the next 30 to 366 days.
- Library: each rules-library entry with its status, check date and link health, from `Business/Library` or, until
  that exists, the shipped `skills/country-rules/library`. It never opens a link.
- Backend: `views/` adds six owner-only routes under `/api/apps/venture-control/views` (five GETs, one POST for the
  mark), wired through `suite_routes.py`, and one `permissions.api` entry. `network`, `spawn`, `cron` and `storage`
  stay `false`. There is no send, mail or scraping endpoint. The views refuse a Business folder that is a link,
  sits inside a code repository or holds the app's folder.
- UI: `ui/src/BusinessViews.tsx` and `ui/src/business-views.mjs`, tested by `ui/tests/business-views.test.mjs`.
- `client-communication` 1.1.0: the Approvals tab writes the sent-log line, and no agent writes `approvals.json`.
  `venture-workspace` names the Business folder setting; the conductor and chief-of-staff get one note each.
- Counts unchanged: 23 agents, 30 skills, 34 SOPs.
- Rules library: `de-marketing` drops its medien-internet-und-recht.de explainer link (the domain does not
  resolve); its OLG Hamm 2023 point needs a reachable source at the next library refresh.
- Tests: the pins the 0.12.0 to 0.16.0 changes left behind now follow the package (8 layout nodes, 23 agents, the
  product trio, folders by area, code-of-conduct first, the three research templates); no check was removed.
- UI: `ui/dist/index.mjs` is rebuilt for 0.17.0.
- Open: the shared session-folders kit asks an app with 38 agents or fewer for one folder per agent, and Venture's
  folders by area do not follow it yet, so its folder check still fails; that needs a decision first.
- Not checked yet: the views against a real dashboard, and an independent review.

## 0.16.0 - 2026-11-08

Source only; nothing was installed, built or tested yet (the dist bundle and the test run come after the
CLU-2 hold).

- Skills (30): `invoicing-and-collections` (new, owned by `bookkeeping-lead`): what every invoice shows, the note
  per case (Germany: VAT or section 19 UStG; Spain: IVA and IRPF; the EU reverse charge with VIES; clients outside
  the EU), deposits and milestones, the invoice register with numbers given only when the person agrees, reminders
  at 3, 14 and 30 days with the default interest and fixed compensation, the tax calendar, time and expenses per
  project and the monthly export for the adviser. `country-rules` 1.1.0 adds the `tax-calendar` topic and names
  `Business/Company/setup.md` (it said `setup.json`); `client-folders` 1.1.0 adds the offboarding record.
- Rules library: `de-tax-calendar` (UStG 18 and 18a, EStG 37, AO 149, read 2026-11-08) and `es-tax-calendar`
  (explainer only; the AEAT pages are still to verify), the template entry, the README counts, a watch-list row for
  the end of the German new-business rule in 2026, and `used_by` for the entries the money SOPs cite.
- SOPs (34): `tax-calendar` (monthly; the person or the adviser files and pays), `acceptance-and-invoice` (only
  accepted work; the VIES check for the reverse charge; finance-lead checks; the number after the person's yes),
  `collections` (weekly; payments only from statements; customer-success-lead's dispute check before levels 2 and
  3), `retainers-and-referrals` (monthly retainer report; one referral ask 30 days after a paid project) and
  `client-offboarding` (handover, access revoked by the person, archive, deletion timers, deletion only after the
  person's yes). `monthly-close` gains the time and expenses step and the adviser export; `operations-review` and
  `weekly-board` read the tax calendar; the morning brief names late invoices and tax dates. The client share in
  `company-metrics` and the weekly board shipped in 0.14.0 and 0.15.0.
- Templates: `templates/finance/` (invoices for a seller in Germany and in Spain, the reverse charge and outside
  the EU, reminders 1 to 3, in English, German and Spanish; the register, time log, expenses and adviser export),
  `templates/operations/tax-calendar.json`, `templates/business/retainer-report.json`,
  `templates/clients/offboarding.json`.
- `bookkeeping-lead`, `finance-lead`, `customer-success-lead`, `client-delivery-lead` and `operations-admin-lead`
  load `invoicing-and-collections`; six roles get one prompt note each and the conductor routes money work.
- Not checked yet: the test suites, the UI build, the German and Spanish wording by a native reviewer, the invoice
  and tax rules by a Steuerberater and a gestor, and an independent review.

## 0.15.0 - 2026-11-08

Source only; nothing was installed, built or tested yet (the dist bundle and the test run come after the
CLU-2 hold).

- Skills (29): `lead-finding` (new; the five search questions, OpenStreetMap through the Overpass API with its
  credit, the company registers, the website check with PageSpeed Insights, the five-point score, the minimal lead
  record and its deletion date). `outreach-planning` 1.2.0 keeps the platform profiles and adds the legal gate per
  channel and country (the stricter country wins, unknown means blocked), digital first, the consent log and the
  do-not-contact list, letters through a print-and-post service with its data processing agreement, the weekly plan
  (in Germany the 8 and 10 hour day from `de-side-job`) and the numbers per channel. `company-metrics` 1.2.0 adds
  `channel-funnel`, `revenue-per-source`, `cost-per-reply` and `cost-per-win`.
- SOPs (29): `lead-finding` (web steps read only, the legal gate by `policy-compliance-reviewer`, lead records only
  after the person agrees) and `outreach-campaign` (weekly plan, drafts per allowed route, the gate check on the
  day, a send request the person carries out by hand, the contact record after the person says what went out).
  `sales-pipeline` is rewritten for services: stages from found to referral asked, objections on the
  do-not-contact list at once, consents only from proof, the 6-month deletion check and a deletion only after the
  person's yes. `daily-operations` and `weekly-board` gain a pipeline step; `metrics-review` reads the numbers per
  channel and lead source.
- Templates: `templates/outreach/` in English, German and Spanish (website check, letter, call script, connection
  note, follow-ups, Art. 14 notice, reply card, opt-in page, double opt-in email, newsletter); the notice and the
  opt-in page open with "Draft for review. Not legal advice." and the rest with "Draft. Not sent."
  `templates/pipeline/` holds blank lead, do-not-contact, consent-log and weekly-plan records.
- `lead-researcher` and `sales-lead` load `lead-finding`, `policy-compliance-reviewer` loads `outreach-planning`;
  seven roles get one prompt note each and the conductor routes leads and pipeline.
- Not checked yet: the test suites, the UI build, the German and Spanish wording by a native reviewer, the
  outreach rules by a lawyer, and an independent review.

## 0.14.0 - 2026-11-08

Source only; nothing was installed, built or tested yet (the dist bundle and the test run come after the
CLU-2 hold).

- Skills (28): `offer-design` (the Check, Build and Run catalog, paid discovery, the cost floor, a dated market
  check, three tiers, the weekly hours), `proposal-writing` (problem to proposal; software engineering
  estimates and never prices), `contracts-and-ndas` (the kit, the language and law rule, the data processing
  annex, the clauses to check, the being-hired review and the client share), `client-checks` (register, VIES,
  business status outside the EU, EU sanctions lists, status risk) and `client-communication` (three approval
  levels, AI disclosure, the weekly status report, the sent log). `company-setup` now holds the setup questions
  and a setup checklist cited from the home-country pack (registration, social security, VAT status, the
  employer check, insurance, the legal notice, records). `outreach-planning` adds platform profiles, kept by
  hand; `company-metrics` adds `client-share` (warning at 50 percent, alarm at 70).
- Templates in English, German and Spanish: `templates/contracts/` (NDA mutual and one-way, contract for time,
  contract for a result, statement of work, change request, acceptance note, data processing annex, retainer,
  subcontractor; the TRADE contract in Spanish with an English reading copy), `templates/sales/` (discovery
  questions, proposal) and `templates/communication/` (client messages). Every contract file opens with
  "Draft for review. Not legal advice." The templates hold no client data.
- SOPs (27): `company-setup`, `offer-design`, `discovery-call`, `proposal`, `nda`, `client-onboarding` and
  `change-request`, each ending in a draft or in a record written only after the person says so; the web role
  reads and writes nothing. `contract-review` adds the being-hired list and a status-risk step,
  `customer-support` an approval-level step, `client-delivery` the status from the project's `swe/` folder, a
  weekly status draft and the acceptance note, `linkedin-publishing` a profile check.
- Ten roles load the new skills, each with one prompt note; the conductor routes setup and sales.
- Not checked yet: the test suites, the UI build, the German and Spanish wording by a native reviewer, the kit by
  a lawyer, and an independent review.

## 0.13.0 - 2026-11-08

Source only; nothing was installed, built or tested yet (the dist bundle and the test run come after the
CLU-2 hold).

- 30 to 23 agents. The last seven engineering roles retire; their duties move to the
  `software-engineering-control` app's 0.13.0 skills, and two review duties stay in Venture
  (also in `data/roster.v1.json`):

| Retired role | Duty | New owner |
|---|---|---|
| `integration-engineer` | Integrating reviewed changes and keeping API, schema and data contracts compatible | `implementation-engineer-swe` (software-engineering-control, `integrations` skill) |
| `integration-engineer` | Third-party APIs, webhooks and their sign-in | `implementation-engineer-swe` (software-engineering-control, `integrations` skill) |
| `integration-engineer` | Review owner of the backend and data contract checks (coverage control-12) | `final-verification-agent` |
| `evaluation-engineer` | Evaluation of AI features: test sets, held-out and adversarial cases, model-graded checks and their limits | `test-engineer-swe` (software-engineering-control, `ai-evaluation` skill) |
| `evaluation-engineer` | Honest reports of failed, skipped and unavailable checks | `test-engineer-swe` (software-engineering-control, `ai-evaluation` skill) |
| `performance-reliability-engineer` | Performance and reliability budgets, load and fault tests | `test-engineer-swe` (software-engineering-control, `reliability` skill) |
| `performance-reliability-engineer` | Finding the cause of slow or failing systems | `debugging-engineer-swe` (software-engineering-control, `reliability` skill) |
| `performance-reliability-engineer` | Review owner of the AWS operations, resilience, performance and efficiency checks (coverage control-05, 06, 07, 09) | `aws-operator-swe` (software-engineering-control, `aws-cli` skill) |
| `release-coordinator` | Release readiness from evidence, release notes and rollback, without bypassing signing, submission or production approval | `repo-maintainer-swe` (software-engineering-control, `release-coordination` skill) |
| `release-coordinator` | Review owner of the AWS build and deployment checks (coverage control-04) | `aws-operator-swe` (software-engineering-control, `aws-cli` skill) |
| `mcp-security-engineer` | Agent and MCP tool security: fail-closed tool policy, path and URL safety, scoped approvals, redaction and abuse tests | `security-reviewer-swe` (software-engineering-control, `agent-tool-security` skill) |
| `project-generator-maintainer` | Project templates that validate names and paths, refuse silent overwrite and come with tests | `repo-maintainer-swe` (software-engineering-control, `project-scaffolding` skill) |
| `ui-accessibility-reviewer` | Independent review of visual hierarchy, states, text size, screen reader, keyboard, contrast and motion in delivered interfaces | `code-reviewer-swe` (software-engineering-control, `accessibility-review` skill) |
| `ui-accessibility-reviewer` | Accessibility while building the interface | `ui-engineer-swe` (software-engineering-control, `accessibility-review` skill) |
| `ui-accessibility-reviewer` | Accessibility notes in the hand-off packet and review owner of the product and frontend checks (coverage control-11) | `product-designer` |

- The `engineering-platform` department becomes `quality-risk` "Quality & Risk"
  (`final-verification-agent`, `incident-commander`, `security-privacy-reviewer`), rewritten to business
  duties: every draft checked before you see it, business incidents and the 72-hour breach clock (system
  incidents go to the software-engineering-control app), data processing agreements with their AI-tool annex.
  `knowledge-curator` keeps the rules library. Tiers: 3 read-only, 3 research, 12 writers, 4 reviewers and
  the conductor. `apple-platform-skill-pack` is loaded by the three product roles only.
- Skills (23): `code-of-conduct` (every agent's first skill), `rules-library`, `country-rules`,
  `situation-advice`, `client-folders`. `swe-handoff` now writes `handoff.json` and `spec.md` into the
  client project's `spec/` folder and reads the app's `swe/` folder back as evidence.
- Rules library: `skills/country-rules/library/` ships 18 EU, 16 DE and 18 ES entries, a 15-topic template
  and the watch list, read on 2026-11-08. Its README lists the entries without an official link and the links
  still to verify; those are not checked and are never cited as checked.
- SOPs (20): `situation-advice` ("ask the chief") and `library-refresh` (monthly; the web role reads, the
  curator writes). `data-subject-request` adds lead records, objections, the do-not-contact entry and a
  deletion plan; `incident-escalation` carries the 72-hour clock; the morning brief names watch-list dates.
- Folders (9): Venture, Conductor, Company (with Finance), Growth, Pipeline, Clients, Library and Products;
  one folder per client project, `Venture/Clients/{client}/{project}`, from `tools/folder_for.py`. The AWS
  node leaves Venture's layout. `templates/clients/` holds the client, project, retention and hand-off
  templates; `data/venture-register.v1.json` holds own-product ventures only.
- Not checked yet: the test suites, the UI build, the library link check and an independent review.

## 0.12.0 - 2026-11-08

Source only; nothing was installed.

- 43 to 30 agents. Three new roles: `product-lead` (from `product-manager`,
  `technical-product-manager`, `specification-agent`, `task-graph-planner` and `apple-planner`),
  `product-designer` (from `interaction-designer`, `content-designer` and
  `accessibility-specialist`) and `lead-researcher` (Sales: finds and checks possible clients in
  public sources, never contacts anyone). `ux-researcher` takes market research from
  `apple-market-researcher`, `data-metrics-lead` takes product analytics from
  `analytics-specialist`, and `finance-lead` takes the business plan from `apple-financial-planner`.
  `frontend-engineer`, `backend-api-engineer`, `build-test-engineer`,
  `database-migration-engineer` and `engineering-platform-lead` retire: building software belongs
  to the `software-engineering-control` app. Tiers: 3 read-only, 3 research, 13 writers,
  7 reviewers, 3 builders and the conductor.
- Every duty has an owner (also in `data/roster.v1.json`):

| Retired role | Duty | New owner |
|---|---|---|
| `product-manager` | A bounded product outcome: scope, measurable success and the rollout decision | `product-lead` |
| `technical-product-manager` | Dependencies, platform constraints, migration order, risks and operational readiness | `product-lead` |
| `specification-agent` | Testable functional and non-functional requirements with state and traceability coverage | `product-lead` |
| `task-graph-planner` | An acyclic task graph with capabilities, owners, tests, dependencies and independent reviewers | `product-lead` |
| `apple-planner` | Plans for Apple targets: app concept, platforms, project structure, deployment path, phases and gates | `product-lead` |
| `apple-planner` | Building for Apple platforms | `software-engineering-lead-swe` (software-engineering-control) |
| `apple-market-researcher` | Market, category, competitor and user-demand research | `ux-researcher` |
| `interaction-designer` | Journeys, navigation, gestures, keyboard paths, feedback and restoration | `product-designer` |
| `content-designer` | Interface wording for state, consequence, recovery and destructive actions | `product-designer` |
| `accessibility-specialist` | Testable accessibility requirements across assistive technologies, input methods, text size, motion and contrast | `product-designer` |
| `analytics-specialist` | Product analytics and event tracking that collects the minimum and excludes sensitive values | `data-metrics-lead` |
| `apple-financial-planner` | The business plan: value proposition, revenue model, pricing tiers, unit economics and go-to-market budget | `finance-lead` |
| `frontend-engineer` | Accessible, responsive web interfaces | `ui-engineer-swe` (software-engineering-control) |
| `backend-api-engineer` | Contract-first, authenticated, idempotent service and API behaviour | `implementation-engineer-swe` (software-engineering-control) |
| `build-test-engineer` | Reproducible builds and tests with exact outcomes | `test-engineer-swe` (software-engineering-control) |
| `database-migration-engineer` | Transactional schemas and reversible migrations with rollback evidence | `database-specialist-swe` (software-engineering-control) |
| `engineering-platform-lead` | Building and verifying software, adapters and integrations | `software-engineering-lead-swe` (software-engineering-control) |
| `engineering-platform-lead` | Software design and architecture | `software-architect-swe` (software-engineering-control) |
| `engineering-platform-lead` | The technical plan of a venture experiment (venture-experiment implementation-plan) | `product-lead` |
| `engineering-platform-lead` | The independent review of a venture experiment (venture-experiment review) | `security-privacy-reviewer` |

- The conductor proposes software work to `software-engineering-lead-swe` as a hand-off packet, yes
  first; without that app the packet stays in Venture. The `apple-ecosystem` department is gone
  (15 departments); `apple-platform-skill-pack` is loaded by 12 roles, pack owner `product-lead`.
- Web roles: `research-opportunity-lead`, `ux-researcher` and `lead-researcher` (the web switch,
  the UI and `tools/verify_single_venture.py` follow). The verifier refuses any of the 16 retired
  roles if it comes back, by name or file.
- Skills (18): `software-delivery` becomes `swe-handoff`, `operations-admin` becomes
  `company-setup` (all its records and limits kept), `distribution-planning` becomes
  `outreach-planning`, and `board-preparation` with `founder-briefing` becomes `weekly-rituals`.
  Capability IDs of the same names stay.
- SOPs (18): `youtube-production` and `dream-mode-dry-run` are parked in `sops/parked/`, kept on
  file and off every active list. SOP steps of retired roles moved: `weekly-board` risks and
  `venture-experiment` review to `security-privacy-reviewer`, `venture-experiment`
  implementation-plan to `product-lead`.
- Folders (18): `Product & Design/Apple`, `Web & AWS Engineering/Frontend` and
  `Web & AWS Engineering/Backend & Data` are gone; defaults moved to `product-lead`,
  `integration-engineer` and `final-verification-agent`. Coverage owners 09 to 12 moved too.
- One roster: `data/roster.v1.json` replaces `data/role-intents.v1.json` and
  `data/suite-role-intents.v1.json`.
- Goal reset: the seed goal is client services first, own products later; the revenue target is
  yours, set at setup, with no built-in number.
- `data/operating-contract.v1.json` gains two rules: Venture prepares and you send, and one
  writer per path.
- Docs: the README follows; `docs/WEB_AWS_ENGINEERING.md` is a pointer to the
  `software-engineering-control` app.
- Kept as history, unchanged: `company/suite-operating-index.v1.json`, the three
  `resource-provenance.v1.json` snapshots, `data/decision-register.v1.json` and the dated
  entries below.

## 0.11.0 - 2026-11-08

Source only; nothing was installed.

- Removed the 14 Venture Apple copies; the Apple team of the `software-engineering-control`
  app covers each of them (that app's 0.12.5 closed the two gaps a role-by-role check found):
  the 10 builder copies (`apple-backend-engineer`, `apple-frontend-engineer`,
  `apple-qa-release-engineer`, `apple-design-system-engineer`, `ios-engineer`,
  `ipados-engineer`, `macos-engineer`, `watchos-engineer`, `visionos-engineer`,
  `widget-app-intents-engineer`), `principal-apple-architect`, `swift-concurrency-reviewer`,
  `apple-security-compliance` and `apple-ui-ux-designer`. Venture now ships 43 agents
  (6 read-only, 3 research, 17 writers, 8 reviewers, 8 builders and the conductor).
- Kept: `apple-planner`, `apple-market-researcher`, `apple-financial-planner`, the
  `Product & Design/Apple` folder (default `apple-planner`), `apple-platform-skill-pack`
  (now 24 roles, pack owner `apple-planner`) and the `apple-control-plane` and
  `apple-engineering` capabilities.
- `company/organization.v1.json`: the empty `apple-platform` department is gone
  (16 departments); `apple-ecosystem` keeps its three roles, a mission that matches them and
  only the capabilities they request (`coding` and `security-review` dropped). The Control
  page's department cards follow.
- `company/agent-wiring.v1.json` and `company/suite-display-index.v2.json` lose the 14 rows;
  the conductor's digest is re-pinned in the display index.
- Conductor and `venture-workspace`: the Apple folder line names the three roles; native
  Apple architecture, design, builds and reviews go to the Apple team.
- `tools/verify_single_venture.py` refuses any of the 14 if it comes back, by name or file.
- Kept as history, unchanged: `company/suite-operating-index.v1.json`, the three
  `resource-provenance.v1.json` snapshots and the dated entries below.

## 0.10.0 - 2026-11-07

Source only; nothing was installed. This version also ships the round 2 changes listed
under "Unreleased - round 2 fixes" below, which kept the version at 0.9.0.

- Apple hand-off: Venture now hands Apple build, test and release work to the Apple team
  of the `software-engineering-control` app, its conductor `software-engineering-lead-swe`
  and its seven -ap agents (`architect-ap`, `platform-engineer-ap`, `backend-engineer-ap`,
  `designer-ap`, `builder-ap`, `reviewer-ap`, `product-release-ap`), always through the
  Venture conductor. The retired `apple-engineering-control` app is no longer named in an
  agent, skill, doc or the UI. Signing, notarization, App Store submission and TestFlight
  distribution stay with the person; the -ap agents only prepare them.
- 42 agent files reworded to match: the 21 cross-platform roles, the 7 Apple planning
  roles, the 10 Apple builder copies (the QA copy's mission and description too),
  `evaluation-engineer`, `integration-engineer`, `frontend-engineer` and the conductor.
- Conductor: the team counts as present only when Core's installed-agent list names
  `software-engineering-lead-swe` and all seven -ap agents, each in its own
  `software-engineering-control--<name>.json` file; then the hand-off goes to
  `software-engineering-lead-swe` in folder `Software Engineering/Conductor`. A missing -ap
  agent means that app's Apple group is off, which reads as not present; a namesake in
  another file reads as unknown. Not present or unknown means plan only.
- Control page: the "Apple team app" line is now "Apple team" and follows the same rule
  (`ui/src/apple-team.mjs`, new reason `agents_missing`).
- `apple-platform-skill-pack` points at the 97 Apple skills that ship inside
  `software-engineering-control` (`apple/library/agent-system/skills/`).
- The `venture-control` and `venture-workspace` skills, the README and
  `docs/WEB_AWS_ENGINEERING.md` say the same.
- `ui/dist/index.mjs` rebuilt with esbuild 0.24.2 from the lockfile. The previous bundle
  had been assembled by hand, so its diff is larger than the source change.
- Digests re-pinned in `company/suite-display-index.v2.json` (43 rows) and
  `company/workspace-extension.v1.json` (2 rows). This also fixes the `operations-admin-lead`
  digest, which had been taken from a CRLF copy.
- New `tests/test_r22_apple_handoff.py`; the Apple role, web switch and cross-platform
  tests follow the new wording.
- Kept as they are: Venture's own Apple roles and the `apple-control-plane` and
  `apple-engineering` capability labels. Retiring the Apple builder copies is a separate,
  later change.
- Still open: live install acceptance (Luis has not allowed installs).

## Unreleased - round 2 fixes (2026-10-08)

Source only; nothing was installed and the version stays 0.9.0.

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
