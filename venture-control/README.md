# Venture

Version 0.9.0 ([CHANGELOG.md](CHANGELOG.md)).

Venture is one KiroCrew package (`venture-control`). Research and Finance are
internal modules, not separate installations. The package ships 57 agents (its
own `venture-control-conductor` plus 56 specialist roles), 19 skills (18 app
skills plus the `setup/session-folders` step) and 20 SOP documents. It has no
third-party skill: `graphify` was dropped in round 2 because it needs a command runner
and a PyPI install at run time, which no Venture role has.

**Runs executable code: trust this app alone.** It ships a backend process and in-gateway Python route hooks, which KiroCrew refuses to run for a third-party app until you trust it: add `venture-control` to `agent.apps_trusted` (and to `agent.apps_trusted_local` when installed from a local directory). Do not set `agent.apps_allow_third_party=true`, which admits every third-party app's code (KiroCrew App Kit publishing guide, section 9).

## Agents

Start with **venture-control-conductor**. It explains the app, adapts to the
working mode you pick (Teach me, Build with me, Execute and report), does bounded
read-only work itself and starts the right specialist only with your yes. It
proposes the agent, its Venture folder, a title and the seed text, then calls
KiroCrew's `session_create` and `session_send`. It holds those two as per-tool
`@kirocrew-dashboard` refs that are never auto-approved, so KiroCrew asks before
each call. If KiroCrew refuses a start, the conductor writes a handoff for your
`kirocrew-conductor` instead. The app's own backend still has no spawn permission.

Real Apple build, test and release work is not done in Venture: its Apple roles
plan and write files. The Overview line `Apple team app: present / not present /
unknown` reads KiroCrew Core's own agent list (`GET /api/agents/installed`, the
one Core read added for it). When it shows `Apple team app: present`, the
conductor proposes a hand-off to `apple-engineering-control-conductor` in
`Apple Engineering/Conductor`, with the same yes-first `session_create`;
`not present` and `unknown` both keep the work a plan inside Venture.

Every agent follows one pattern, the same one the other apps in this checkout use:

- `tools` is the minimum the role needs: 7 read-only roles get `fs_read`,
  `grep`, `glob` and `thinking`; 3 research roles add the two web tools below;
  27 writers add `fs_write` (the 10 Venture Apple copies, such as
  `ios-engineer`, also keep read-only `code` navigation); 11 reviewers add
  `code` and `execute_bash`; 8 builders add `code`, `fs_write` and
  `execute_bash`; the conductor adds `execute_bash`. No agent has an AWS tool,
  and only the conductor holds MCP
  tools: the two session verbs above (`includeMcpJson: false` everywhere).
  Web research is on for the three research roles only
  (`research-opportunity-lead`, `ux-researcher`, `apple-market-researcher`):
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

Control (with Legal & Contracts), Product & Design (with its Apple subfolder),
Web & AWS Engineering, Business & Clients (Sales, Customer Success, Growth &
Content), Research, Finance, Library, Operations & Admin, People & Contractors
and Data & Metrics. Each one has a lead agent, its skills, the SOPs it owns and
the blank templates those SOPs name:

- `operations-admin-lead`: `operations-admin` skill, `operations-review` SOP,
  `templates/operations/`. Never buys, cancels, changes access or files.
- `people-contractors-lead`: `contractor-management` skill,
  `contractor-engagement` SOP, `templates/people/`. Never hires, offers, signs
  or grants access.
- `data-metrics-lead`: `company-metrics` skill, `metrics-review` SOP,
  `templates/metrics/`. Never invents a figure or connects to a live system.
- `bookkeeping-lead` runs `monthly-close`; `client-delivery-lead` runs
  `client-delivery` with the business templates; `templates/ventures/` holds six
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

The existing `aws-agent` stays owned by `aws-operations`; AWS & Deployment is
explicitly unavailable in this projection. No AWS call is made by this app. The
Web & AWS Engineering operating contract is `docs/WEB_AWS_ENGINEERING.md`.

## API and backend contract

The browser calls seven surfaces. All but Core's agent list are owner-only:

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
- Core's `/api/sel/events?limit=1000` (GET, owner-only in Core): the Web activity view.
- Core's `/api/agents/installed` (GET; Core does not limit it to the owner): the
  "Apple team app" line.

`/api/app-projections/agents` is also in `permissions.api`; the page source does not
call it. It is kept because the repo-level `tools/verify_single_venture.py` pins this exact
API set, and whether Core's `fetch_own_agent_projection()` needs it is not proven here.

Every JSON response carries `Cache-Control: no-store`, and only text written by
this package reaches the browser (OS paths and Python errors stay in the gateway
log). Writes require the dashboard owner, an enabled app and Core's origin check.

## Sidebar folders

`setup/session-folders.json` declares the Venture folder tree: Venture,
Conductor and the department folders of `workspace/layout.v1.json`, except
`Web & AWS Engineering/AWS & Deployment` (its agent, `aws-agent`, belongs to the
aws-operations app). A
`kirocrew-conductor` chat creates them when you send
`Set up session folders for venture-control.` It only creates missing folders
and never moves or deletes anything. Then open Workspace setup in the app to
anchor those folders. There are 21 folders: one per department or team,
including `Product & Design/Apple` (`apple-planner`), `Operations & Admin`,
`People & Contractors` and `Data & Metrics`. Neither step sets a default agent: set each one in that
folder's settings (`setup/session-folders.json` lists the intended agent).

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
