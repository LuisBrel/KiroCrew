# Personal Crew — agent notes

- This package is the canonical source of `apple`, `briefing`, `date-planner`,
  `google-workspace`, `personal-protocol` and `voice-brief`, and of
  the crons in `crons/`. Edit them here, not in the agents repository.
- `github-public-skills/i-have-adhd` is a third-party copy: change it only as its
  `UPSTREAM.md` describes, and record every local change there.
- `vendor-skills/ego-browser` is vendor-managed (skill text `MIT`, citrolabs/ego-lite; installer-delivered). Edit only
  its `SKILL.md` (the local router), `UPSTREAM.md`, `tools/`, `references/autopost.md`, `references/sites/`
  (the site packs) and `references/linkedin/`
  (the LinkedIn desk, merged from the retired `skills/linkedin`; do not recreate it). Import a vendor
  upgrade with `tools/refresh_ego_browser.py`; never copy a vendor `SKILL.md` over
  the router, and never link this folder to the vendor's copy.
- Credentials come from the macOS Keychain only. Do not add a file fallback.
- Keep every resource path in `app.json` relative to this folder. Run
  `python3 -B -m pytest tests -q` after any change; it checks the manifest, skill
  front matter, links, home-directory paths and the `drive share --anyone` gate.
- `lib/` (Agent Core, sloplib, source verification) is the only home of those
  libraries since 2026-10-01. The briefing engine imports `lib/agent-core` and
  `lib/sloplib` through `skills/briefing/scripts/app_paths.py`. Do not copy
  them into a skill or another app, or back into the agents repository.
- `scripts/_shared/source_verification.py` in `briefing` and `date-planner` is a
  generated copy of `lib/source_verification`. Do not hand-edit it; refresh it
  with `lib/sync_source_verification.py`, and the package test compares it with
  the canonical source.
- The mail rules live once, in `sops/mail-triage.md`. Do not paste them back into
  a skill.
- The venue-verification contract ("the five facts", the source ladder, the recording
  rule, the unverified label, no override) lives once, in
  `sops/venue-verification.md`. `date-planner` and `trip-planner` both link it; do not
  restate it inside a skill.
- Do not add credentials, MCP servers, spawn capability, or backend routes beyond
  `backend/routes.py` without an explicit request and a reviewed manifest. On
  2026-10-24 Luis approved scoped host spawn access for
  `personal-crew-conductor` so it can start bounded Personal Crew background work
  and use the session ledger; this does not authorise another app, another agent,
  session creation or an unapproved external action. `crons/`
  is host-schedule source only: do not declare it in `app.json`
  (`permissions.cron` stays false). The Google inbox triage and Protocol research
  radar remain unregistered. On 2026-11-28 Luis requested four separate Personal
  Crew Radar schedule lanes; keep them disabled until one manual run per lane is
  reviewed, then register each independently if its evidence passes. On
  2026-10-22 Luis explicitly approved one generic,
  zero-model `opportunity_watch` host job covering only public watches under
  `data/alerts/`; that approval does not extend to Apple or Google polling. Private
  state stays in `skills/<name>/state/` and `data/` (the LinkedIn desk's records:
  `data/linkedin/`), both out of git.
- `personal-protocol/` is canonical here since 2026-09-30 (moved from the agents
  repository; do not recreate it there). For Buzz Protocol work read
  `personal-protocol/protocol/RETIREMENT_STATUS_20260925.md`, then
  `CURRENT_STATUS.md`, before touching agents, providers, credentials, relay paths
  or VM state; the MCP-dependent launch paths stay disabled.
- `personal-protocol/lifeos-engine/` is sealed: never edit a file listed in its
  `MANIFEST.sha256`. Near it, read its CURRENT_STATUS.md and PROJECT_CHECKPOINT.md
  and run its prescribed preflight. The radar cron in `crons/` drives this
  engine; never re-bundle it.
- Protocol tests import `personal.protocol.*` through the `personal/` alias
  package. Run them from this folder; do not replace the alias with a symlink.
- `skills/household-finance/` owns private bills, consumption, expenses, debts,
  instalments, budgets and dispute packets under `data/finance/`. It never scans an
  account, goes online, pays, borrows, switches a tariff or sends a complaint.
  Structured imports reject credentials, IBANs, card/full-account numbers and
  payment secrets. Raw PDFs/images may already contain them, so `attach` requires
  an exact owner decision and `--confirm-sensitive`.
- Sensitive finance interpretation belongs only to `finance-analyst`, pinned to the
  advertised local Qwen model. Never fall back to DeepSeek, OpenRouter, Codex cloud
  or another remote model. The deterministic CLI performs every calculation and
  writes append-only versioned JSON/Markdown artifacts.
- Normal Conductor finance work uses `finance.py review-local`, never the generic
  `spawn_run` model field: KiroCrew's spawn schema rejects provider-qualified model
  IDs and the fallback selects the global background model. `review-local` is fixed
  to the loopback oMLX supervisor/model endpoints and returns no ledger values.
- `session-hygiene` files idle Personal Crew canaries under the archive and preserves
  substantive history. The conductor uses ephemeral workers; it must not create
  extra sidebar chats, and it may close only an exact empty or explicitly named
  finished chat.
