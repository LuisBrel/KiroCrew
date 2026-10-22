# kirocrew_apps workspace

This checkout is the canonical source for `nibelung-vault/kirocrew_apps`
(repository ID `1414204383`): nine independently installable KiroCrew apps, each
in its own top-level folder with an `app.json`. The app list, versions and what
each app is are in [README.md](README.md). Before editing inside an app, read that
app's own `AGENTS.md` where it has one (apple-engineering-control, personal-crew,
research-studio, software-engineering-control) and its `README.md`.

## Every app

- Keep each app self-contained: its agents, skills, SOPs, UI, backend and setup
  files ship inside its own folder. Every skill an app uses ships inside that app.
- Every app ships its own conductor, `<app-id>-conductor` (software-engineering-control's
  is `software-engineering-lead-swe`), and declares its Sessions folder tree in
  `setup/session-folders.json`. `tests/test_cross_app.py` enforces both.
- Use only the documented KiroCrew App Kit imports and APIs from the host.
- KiroCrew Core owns agents, sessions, runtime state, provider routing,
  approvals, and audit receipts. Apps must not create shadow authority.
- Treat unavailable host telemetry as `unknown`; never fall back to fixture data
  or infer a runtime fact.
- Do not add credentials, external network access, MCP servers, cron jobs, or
  spawn capability without an explicit scoped request and a reviewed manifest.
- No machine-specific paths in source or docs: resolve from the file's own
  location, the app install folder, an environment variable or config, and write
  `~` or a named placeholder in docs. `tests/test_portability.py` enforces this.
- Keep built `ui/dist/index.mjs` synchronized with its source when changing an
  app UI. Do not commit `node_modules` or secrets.
- Do not add a runtime dependency on a retired legacy company system or its
  records. Imported provenance is reference-only.

## Third-party and shared code

- Put a skill written by someone else in `<app>/github-public-skills/<skill>/`,
  never `<app>/skills/`: keep its upstream `LICENSE`, add `UPSTREAM.md`, list it
  in the manifest as `github-public-skills/<skill>`, and add its entry to
  `tools/upstream-sources.yaml`. Write `unverified` for any provenance field you
  cannot check; never invent a URL or licence. See `docs/github-public-skills.md`.
- The `github-public-skills/` folders are in `software-engineering-control/`
  (`skill-inspector` and 7 mattpocock/skills packages) and `personal-crew/`
  (`i-have-adhd`). On 2026-10-08 learning-hub's `book-to-skill` and
  venture-control's `graphify` were dropped and software-engineering-control's
  `karpathy-guidelines` was replaced by its own `skills/coding-discipline`; do not
  re-add them. The current inventory is in `docs/github-public-skills.md`. The vendor-managed (not permissive) `ego-browser` is in
  `personal-crew/vendor-skills/`.
- The shared libraries (Agent Core, sloplib, source verification) live only in
  `personal-crew/lib/` (moved from the agents repository's `tools/` on
  2026-10-01). Other apps point at it (learning-hub's
  `LEARNING_PROTOCOL_AGENT_CORE`); do not copy them into another app or back into
  the agents repository.
- `aws-operations/` (the `aws-agent` and `aws-cli` skill), `learning-hub/` (the
  bundled Learning Protocol and its skills) and `personal-crew/` (the personal
  skills, the bundled `personal-protocol/` tree and the personal host crons)
  became canonical here on 2026-09-30. Do not recreate any of them in the agents
  repository.

## Per app

- `venture-control/` is ONE installable package (display name Venture) with
  Research and Finance as internal modules under `modules/`. The conversion kit
  was applied and released; it is historical provenance, not a setup procedure.
  Do not rerun the converter, install split packages, or recreate retired
  repository archives. See `docs/SINGLE_VENTURE_MIGRATION.md`. Venture stays the
  main entry; do not register another Business Studio, web/cloud control plane or
  AI Venture dashboard. Read `docs/archive/DRAFT_RECONCILIATION_20260918.md`
  before reviving the old draft structures.
- `software-engineering-control/` is the vendor-neutral engineering team,
  maintained source and installable app in one tree: on 2026-10-02 the separate
  `software-engineering/` source tree was folded into it and its importer was
  retired. Do not recreate `software-engineering/`. Its agents are declared
  `<role>-swe` (KiroCrew dispatches by declared name; `-ap` Apple, plain Venture
  and `-swe` keep the three teams in separate namespaces) and are hand-maintained;
  follow its `AGENTS.md` before editing them. Keep it vendor-neutral and do not
  let it become a second Apple source tree. Validate it from that directory with
  `python3 tools/validate_kit.py`, `python3 tools/check_agent_system_drift.py` and
  `python3 -m pytest tests`. Its routing registry is executable
  (`software-engineering-control/tools/route_work.py`): a handoff names the
  neighbour conductor's registered host agent and grants no capability; KiroCrew
  Core remains the only dispatcher.
- `_sources/apple-protocol-dormant/` is **dormant Apple engineering source**,
  moved here on 2026-09-27, nested inside apple-engineering-control on 2026-09-30
  and moved out of every app root to `_sources/` on 2026-10-08, so no app install
  copies it. It has no `app.json`, so do not install, enable, register, or apply
  it, and do not run its `team-profiles/` artifacts through an applier without a
  separate explicit request. It must not create shadow authority or a second
  runtime.
- `research-studio/` is single-operator software: start from its `AGENTS.md`
  reading order, keep installation, live model calls, Docker execution, external
  network jobs and publication as separate operator-authorized actions, and never
  weaken its identity, approval, path or learner gates to make a demo pass. Its
  manifest permissions are not an OS sandbox; never claim otherwise.
- `agentic-voice-crew-bridge/` adds the Wanda voice chip and page. It must not
  become a second task, scheduler, approval or credential authority: tool
  proposals stay exact one-time KiroCrew approvals and voice never self-approves.
- `pipeline-studio/` bundles the video-pipeline engine in `engine/`; a setting
  can point it at another checkout. It replaces the retired
  `video-pipeline-control` app: do not recreate that app. Run controls are
  Mac/Linux only and answer 501 elsewhere. Treat `engine/` as the bundled engine
  repository, not app code to refactor; its dated records are allow-listed in
  `tests/test_portability.py`.

## Team modes and retirement

- Before preparing any of the five specialist app deployments, follow
  `docs/TEAM_MODE_ROLLOUT.md`. Generate the three-mode prompt block from the
  canonical `docs/shared-team-working-modes.md` with `tools/prepare_team_modes.py`; do not hand-fork
  the contract into personas. Candidates are private, ignored and not installed
  by that tool. Learning then needs its existing course-isolation preparation.
- The source-repository retirement finished on 2026-09-20. Its record is
  `docs/consolidation/retirement/STATUS.md` and `tools/repository_retirement/README.md`;
  `docs/consolidation/` stays at its path because tests and that tool read it.
  Do not reopen completed retirement work. Dated records live in `docs/archive/`
  ([index](docs/archive/README.md)).
- Source publication, native installation and executed workflows are separate
  evidence gates. Do not bypass owner, trust, privacy or permission approvals to
  advance them.

KiroCrew Core changes belong in the separate `nibelung-vault/KiroCrew` checkout
and its own clean worktree; do not mix them into this repository.
