# Venture 0.18.2: release status

Status on 2026-11-08: **reviewed release candidate, not production ready.** The source is complete and
was reviewed, but this version has never been installed or used for real work. The `CHECKS` file
beside each zip records which checks ran on its exact commit and what they returned. Treat this
version as a candidate for a first trial install, not as a finished product.

## What is in it

- One KiroCrew package, `venture-control`, shown as **Venture**. Research and Finance are internal
  modules, not separate installs.
- 23 agents (the `venture-control-conductor` plus 22 specialist roles), 30 skills and 34 SOPs, as
  `app.json` declares them (31 in `sops/`, 3 in the research module; two more are parked in
  `sops/parked/` and not declared). See the [README](../README.md) for the roster, the departments and the folder layout.
- Kits for a one-person services company: company setup, offers, proposals, contracts and NDAs,
  client checks and messages, lead finding and outreach planning, invoicing, reminders, the tax
  calendar and the monthly export for an adviser. Templates come in English, German and Spanish.
- A rules library (EU core plus full packs for Germany and Spain), one file per rule with its
  official link and check date.
- One Venture page with nine tabs. Four of them are the business views (Pipeline, Approvals,
  Calendar, Library): they read your Business folder each time and write only your approval marks
  and the sent log. The page was reworked in 0.18.2 (clearer overview, setup checklist, keyboard tabs;
  see the [CHANGELOG](../CHANGELOG.md)). It was checked in a browser against the host's stylesheet, with
  sample data, not in a running install.
- The agents prepare and you act: no agent sends, signs, pays, files, posts or promises anything.

## Requirements

- KiroCrew 0.8.0 or later (`minKiroCrewVersion`).
- Platforms: `app.json` declares `platform.os` as `macos`, `linux` and `windows` (since 0.18.2). The
  Python suites run on Windows, but no Venture install on any platform has been read back since 0.7.1,
  so read the install result before going further. One part does not run on Windows: the optional
  research-improvement experiment scripts under `modules/research/research_improvement/` need POSIX
  file locks (their README says so). The conductor runs two helper scripts with `python3`
  (`tools/folder_for.py` and `setup/session-folders/session_folders.py check`); a Windows shell may
  only have `python` or `py`, so check that `python3` runs in the gateway's shell first.
- The backend is Python and runs with KiroCrew's own interpreter. It calls the gateway through
  Core's `kiro_crew.apps.gateway_client` (`backend.gatewayClient: "app-token-v1"`) and fails closed
  when that module is missing.
- Trust: the app ships a backend and in-gateway route hooks, so KiroCrew runs them only once you
  trust this app (first-use step 1).

## Host tools and network (0.18.2)

- `permissions.mcpTools` names the conductor's four host verbs: `chat_tag_assign`, `chat_tag_create`,
  `session_create` and `session_send`. KiroCrew 0.12.0.9 turns this list into an allow-list for every
  agent of the app: each host-managed tool the list does not name is withheld, and an empty list
  withholds nothing. Before 0.18.2 the list was empty, so every host tool (artifacts, cron jobs,
  background agents, computer use, messages and the rest) was reachable by all 23 agents. KiroCrew
  matches the bare tool name, which is why the list does not use the `@kirocrew-dashboard/` spelling
  the conductor's agent file uses.
- What that means in use: `mcpTools` allows the four verbs for the whole app, but only the
  conductor's agent file lists them, so only the conductor can start and tag chats, as before. No
  Venture agent can save, change or delete native artifacts, start a Task or workflow, or schedule
  anything. Venture's work goes into your Business folder as files; the Research, Finance and Tasks &
  Artifacts tabs still read the artifacts tagged `venture`, which you or another app save. The Venture page
  itself still saves when you ask it to (the Finance tab's scenario save goes through the app's own
  route, `records/routes.py`, to KiroCrew's artifact handler): `mcpTools` limits the agents, not the page.
- `permissions.network` is `true` because `lead-researcher`, `ux-researcher` and
  `research-opportunity-lead` hold `web_fetch` and `web_search`. They are on at install; the web
  switch on the Venture page turns them off. The backend and the page make no outbound call.
  KiroCrew does not enforce this field.
- This was read in KiroCrew 0.12.0.9's source (`apps/permissions.py`, `apps/bridges_agents.py`), not
  seen in a running install: first-use step 2 checks it.

## What is checked before a candidate is zipped

From the root of a `kirocrew_apps` checkout, on the commit the zip is made from:

- `npm ci` and `npm run check` in `venture-control/ui` (`check` rebuilds `dist/index.mjs` from source
  with the lockfile's esbuild, then `node --check` loads it), and `git diff venture-control/ui/dist`
  read afterwards;
- `python3 -m pytest venture-control tests -q` (the Venture suites, the research-improvement suite and the
  repository-level cross-app tests; the backend tests need `aiohttp`);
- `node --test tests/*.test.mjs` in `venture-control/ui` (unit tests plus spot checks that the built
  bundle contains what the source says);
- `python3 test_browser.py` in `venture-control/workspace/preview` (the offline preview; needs
  Playwright and Chromium, through `CHROMIUM_EXECUTABLE` or `chromium` on the PATH, and writes
  `test-output/`, which git ignores);
- `python3 tools/verify_single_venture.py --require-build` (manifest, roster, counts and the built entry);
- the other apps' suites and the Software Engineering gates, because both apps share the repository rules;
- an independent review of the change.

The `CHECKS` file beside the zip gives each command's result, the commit and the zip's SHA-256. A
check that was skipped or failed is listed as such, never as passed.

## What is not proven yet

- **No live use.** This version has never been installed. The repository's last install record is
  0.7.1 (2026-09-24). Nothing here shows that a real chat, a hand-off between agents, a view or the
  backend works inside a running KiroCrew: the tests run the code outside the host.
- **The legal, tax and language content is web research.** It is not legal or tax advice:
  - a lawyer reviews each contract template before its first use;
  - a native speaker, and a lawyer or adviser, reads the German and Spanish templates (contracts,
    sales, outreach, invoices and reminders) before real use;
  - your Steuerberater or gestor confirms the open questions the rules library marks for them
    (for example Freiberufler or Gewerbe, the one-client tests, Spanish calls to company lines).
- **Three rule links could not be checked by script.** Three deutsche-rentenversicherung.de links
  failed the script's certificate check; open them in a browser and update their check date.
- **Built for one owner.** Three agent prompts (the conductor, `ux-researcher` and
  `research-opportunity-lead`) address the owner by name. Change that before giving the app to
  anyone else.

## First use, in order

1. Install from the unzipped `venture-control` folder (local path) and trust it alone: add
   `venture-control` to `agent.apps_trusted` and `agent.apps_trusted_local`. Do not set
   `agent.apps_allow_third_party=true`.
2. Enable the app, then register each agent (`kirocrew agent create --name <agent> --kiro-agent
   <agent>`) and check `kirocrew agent list`. Enabling alone does not register them. Then open the
   conductor's materialized file (`~/.kiro/agents/venture-control--venture-control-conductor.json`):
   its `managedToolPolicy.exclude` must name host tools such as `cron_add` and `artifact_save`, and
   must not name any of the four verbs above.
3. Optional: in a `kirocrew-conductor` chat, send `Set up session folders for venture-control.` It
   creates `Venture`, `Venture/Conductor` and one folder per agent (for opening a specialist by hand),
   only the missing ones. Set each folder's default agent by hand (`setup/session-folders.json`
   lists the intended one).
4. Open the Venture page, go to Workspace setup and apply the folder plan. This anchors `Venture`
   and `Venture/Conductor`; the four business views need it.
5. Make a Business folder outside every code repository and set it as the work folder of the
   `Venture` chat folder, so the four views can read it.
6. Open the conductor as a normal chat in `Venture/Conductor` (an app-scoped session cannot start
   other chats) and ask for company setup. It proposes starting `operations-admin-lead` in
   `Venture/Company` for the `company-setup` SOP, which asks the setup questions once and builds
   your checklist from your home-country pack.
7. Do the reviews listed above (lawyer, native speaker, adviser) before the first real client
   message, contract or invoice.
8. Record what worked and what did not: that is the first live acceptance this app gets.

## The zip

The zip holds the `venture-control` folder exactly as committed (made with `git archive`, so no
caches, test output or local files). It is kept in `venture-control/dist/` of the checkout, with its
`CHECKS` file; git ignores that folder, like every zip in this repository, so the zip is never part of
a commit or of the next zip. It does not hold the repository's own tools and tests outside this
folder, such as `tools/verify_single_venture.py`; run those from a `kirocrew_apps` checkout. The
README names a few repository documents outside this folder; they exist only in a checkout.
