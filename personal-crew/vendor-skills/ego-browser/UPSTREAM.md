# Upstream: ego-browser

| Field | Value |
|---|---|
| Upstream repository | `https://github.com/citrolabs/ego-lite`, folder `skills/ego-browser/`. The 2.1.0 copy was imported from the Ego Lite installer's canonical skill directory on 2026-10-23; the vendor file is a short bootstrap that delegates to `ego-browser skill`. |
| Pinned commit | `unverified` (none recorded; vendor version `2.2.1`, dated 2026-10-16 in its front matter) |
| Upstream version | `2.2.1` |
| Vendored on | `2026-11-22` (refreshed 2.2.0 -> 2.2.1 from the installer's canonical skill directory, `~/.local/share/ego/ego-skills`) |
| Licence (SPDX) | `MIT` for the repository's contents, per its README and `LICENSE` ("Copyright (c) 2026 CitroLabs"), read 2026-10-01; the Ego Lite browser itself is a separate free download. The agents catalog had recorded `Proprietary-installer`; Luis decided on 2026-10-01 to record MIT (E9-D3). No `LICENSE` file ships in this folder yet: it is copied from upstream by hand on the Mac (round-11 runbook R11-G.1). |
| Upstream copyright | `Copyright (c) 2026 CitroLabs` (upstream `LICENSE`, read 2026-10-01) |
| Vendor `SKILL.md` sha256 | `45784c308641ee6eedd1f853baf8041259f2474481d2ee18c5f8d649fcd7f7d4` (`references/vendor-SKILL.md`) |

The folder stays under `vendor-skills/` because the Ego Lite installer, not git,
delivers and upgrades it, and `tools/refresh_ego_browser.py` imports each upgrade.

On 2026-10-23 the vendor skill, install reference and installer script were
refreshed from Ego Lite 2.1.0. On 2026-11-11 the vendor files were refreshed to
2.2.0 with `tools/refresh_ego_browser.py --from ~/.local/share/ego/ego-skills`
(`references/vendor-SKILL.md` and `references/install.md` changed; the router,
site packs, LinkedIn desk, posting controls and private records were preserved).
The same day the three discovery links then known from the Ego Lite installer
(`~/.agents/skills`, `~/.claude/skills`, `~/.kiro/skills`) were repointed from the
raw vendor folder to this guarded router, which is the one alias the preflight
accepts; the originals are recorded in `~/.ego-browser-links-backup-20261111/`.

On 2026-11-28, preflight found additional Antigravity discovery paths and five
aliases still resolving to the raw vendor copy. `repair_discovery_links.py`
backed up and reconciled those links to the guarded router. The Codex and
KiroCrew crew-skill aliases already pointed to that same router. The reversible
backup is `~/Library/Application Support/ChatWorkspaceSafety/backups/ego-browser-links-20261128T195219Z/`.
The preflight now checks both `~/.gemini/config/skills` and
`~/.gemini/antigravity-cli/skills`. The live preflight passed with Ego Lite
0.6.3.17 and vendor skill 2.2.1.

The site-pack linter was run on 2026-11-28 against all 17 site recipe files:
150 table actions, zero findings.

## Where it came from

Moved on 2026-10-01 from the agents repository's
`skills/external-skills/ego-browser/`, byte for byte (21 files). That copy already
carried one local change: a narrowed `description` (below).

## Which files are whose

| File | Owner | A refresh may replace it |
|---|---|---|
| `SKILL.md` | Personal Crew (local router) | no |
| `UPSTREAM.md`, `tools/` (including `tools/linkedin/`) | Personal Crew | no |
| `references/linkedin/` | Personal Crew (the LinkedIn desk) | no |
| `references/sites/` | Personal Crew (the site packs) | no |
| `references/autopost.md` | Personal Crew (the autopost rules; the switch is `tools/autopost.py`) | no |
| `references/vendor-SKILL.md` | vendor, verbatim | yes |
| `references/api.md`, `install.md`, `clearing-state.md` | vendor (`install.md`: see below) | yes |
| `learnings/`, `scripts/install.sh` | vendor, verbatim | yes |

The desk's private records are not in this folder: they live in the app's
`data/linkedin/` (`tools/linkedin/desk_paths.py`), which a KiroCrew app update keeps
and a refresh never touches. The autopost switch, its audit log and its previews
live beside them in `data/ego-browser/`.

## Local changes

- 2026-11-30 (Personal Crew): propagate an explicitly inherited YouTube move
  lease descriptor through the bounded runner to its browser client, so recovery
  cannot mistake an orphaned command for a finished worker.
- 2026-11-30 (Personal Crew): update YouTube private playlist create, rename,
  reorder and add/remove recipes from a live Ego Lite probe on an owner-approved disposable
  playlist; verify the exact target, privacy and video after changes.
- 2026-11-30 (Personal Crew): record the observed YouTube subscription menu and
  confirmation flow, verified after reload with the original state restored.
- 2026-11-30 (Personal Crew): the site-pack linter distinguishes JavaScript
  fences from JSON, checks documented numbered-page aliases such as `p1`, and
  rejects pacing waits over 30 seconds. Fixture coverage checks each rule.
- 2026-11-29 (Personal Crew): match explicit site names as whole terms instead
  of routing generic words such as `report`, `booking`, `inbox`, or `electricity bill`
  to a named provider. An exploratory two-stage Laya grouping was not adopted:
  on synthetic probes it confidently mapped a bus timetable to SJ and a cloud
  bill to Pepe Energy. Smaller unclamped buckets are not proof of calibration;
  the 11+ bucket warning remains unresolved and ambiguous routes fall back.
- 2026-11-29 (Personal Crew): distinguish verified page readback from an
  unverified local-model summary. A public-page smoke test produced a claim
  absent from its source; callers must check draft claims against the page.
- 2026-11-29 (Personal Crew): Laya browser decisions reject unoffered choices
  and invalid confidence values, and escalate when the selected choice bucket's
  temperature was clamped. This preserves the separate action permission gate.
- 2026-11-29 (Personal Crew): preflight recognizes only this router or the
  canonical installed router as managed discovery targets, and compares the
  vendor skill, references, installer and learning files against the installed
  vendor copy even when its version is unchanged. It reports drift without modifying vendor or local recipes,
  and warns when the installed vendor skill is unavailable so the comparison cannot be performed.
- 2026-11-29 (Personal Crew): bounded `ego-read` output to a short result from a
  loopback-only local summarizer; raw DOM stays inside the local executor and
  its bundled Briefing dependencies are available from Laya's Python runtime.
  Resolve all host A/AAAA answers before a real read and use a proxy-free client
  for page summaries.
  Verified page text is screened before TaskSpace finish or hand-off. URL and
  action candidates now reject Chromium numeric loopback forms and normalized
  write labels. Site routing and the assistant preview wording were corrected.
- 2026-11-29 (Personal Crew): the shared `laya.sh ego-read` executor now owns
  authorized read-only page actions. The router and site guidance distinguish
  it from `route-site` and `laya_driver.py run-loop`, which only select. The
  personal-assistant prompt routes reads through the executor; account writes
  remain behind the site's existing exact-target approval gate.
- 2026-11-26 (Personal Crew): documented the local vision and Laya text
  classification workflow in `references/sites/vision/guide.md` and
  linked it from the local router. This does not modify the vendor skill.
- 2026-10-01 (agents repository): the `description` was narrowed. The vendor
  text told agents to read this skill by default for any browser need, to prefer
  it over other browser tools, to use the user's logged-in sites and personal
  context, and to use it for QA and app-quality review (Browser QA was retired).
  The new text names it an adapter that grants no browser, account or sign-in
  authority.
- 2026-10-01 (Personal Crew): the vendor `SKILL.md` moved verbatim to
  `references/vendor-SKILL.md`. `SKILL.md` is now a local router that keeps the
  narrowed description and adds a preflight, the authorization and secrets rules,
  hard timeouts and bounded retries, verify-before-next, state clearing and an
  error table.
- 2026-10-01 (Personal Crew): new `tools/preflight_ego_browser.py`,
  `tools/run_ego.py` and `tools/refresh_ego_browser.py`.
- 2026-10-01, round 9 (Personal Crew): the retired `skills/linkedin` skill was
  merged in as the router's section 8, with `references/linkedin/` and
  `tools/linkedin/`; its ego-browser verb map was rewritten to the 2.0.0 names in
  `references/api.md`. The preflight now looks the command up through
  `EGO_BROWSER_BIN`, `PATH` and `~/.local/bin`, stops with exit 78 on an OS without
  Ego Lite, reports the vendor and app versions and warns about other
  `ego-browser` copies; `run_ego.py` gained `--helpers` (`reuseOrGoto`), bounded
  retries for idempotent scripts and a JSON error line; the refresh tool now
  refuses to write `references/linkedin/`, `tools/` or the LinkedIn records, which
  moved from `skills/linkedin/state/` to the app's `data/linkedin/`.
- 2026-10-01, round 9 formatting (Personal Crew): `tools/linkedin/format_post.py`
  (source draft to exact text, Unicode sans-serif styles, UTF-16 limits, readback
  verify) and the read-only `tools/linkedin/composer_readback.js` replace
  `rich_copy.py`; the flow is in `references/linkedin/formatting.md`.
- 2026-10-01, round 9 sites (Personal Crew): new `references/sites/` (an index,
  shared rules and seven site packs: Gmail; Drive, Docs, Sheets and Slides;
  Calendar, Tasks, Contacts and Forms; Google Scholar; arXiv; YouTube and Studio;
  any other site) and `tools/sites/` (URL builders, the T0/T1/T2 tier table and
  gate, a pack linter, a read-back check). The refresh tool protects
  `references/sites/`; `tools/sites/` was already covered by `tools/`.
- 2026-10-01, round 11 (Personal Crew): the "post for me" switch, default OFF.
  New `tools/autopost.py` (on only at an interactive terminal with a typed phrase;
  off, status, check, begin, finish), `references/autopost.md` and an
  `autopost_eligible` list in `tools/sites/tiers.json` (five publish actions;
  `tiers.py` is unchanged). One pointer line each in the router, `common.md` §4
  and §6, `browser-ops.md` §0 and `desk.md` Gate 6. The router dropped its two
  References bullets for `vendor-SKILL.md` and `api.md` (SE-W3), which its
  opening paragraph already names. The refresh tool protects `references/autopost.md`.
- 2026-10-01, round 12 (Personal Crew): posting only on demand (Luis, 21:41). Even
  with autopost ON, a post starts only at Luis's request in the conversation, the
  agent shows the exact draft first, and `tools/autopost.py begin` refuses without
  `--approved-sha` (the draft's sha256, from the new `draft` command) and
  `--approval-quote` (his words), both written to the audit line; a text already
  autoposted is refused, and `check` and `begin` refuse and switch OFF in a run
  KiroCrew marks as unattended. ON now removes only the hand-off. Wording updated in
  `references/autopost.md`, the router §2, `common.md` §4, `browser-ops.md` §0 and
  `desk.md` Gate 6.
- 2026-10-01, round 13 (Personal Crew): every `tools/linkedin/state.py` command in
  `references/linkedin/` now names a real subcommand and real flags (32 did not:
  `list-ideas`, `append`, `get`, `report`, `due-reviews`, `archetypes`, `leads`,
  `saturation`, `score`, `--chars`, `--post-slug`, `--state-dir` and others), the
  sweep stages and idea statuses are the ones the tool accepts, and the weighted
  score formula in `templates/idea-pitch.md` matches the weights `add-idea` uses.
  The app's `tests/test_ego_linkedin_doc_commands.py` parses each one with the
  tool's own parser. No tool, router line or autopost rule changed.
- 2026-10-02, round 14 (Personal Crew, R13-Q-D3): the record schemas in
  `references/linkedin/` (mainly `state-schema.md`, plus `discovery.md`,
  `engagement.md`, `review-cadence.md`, `desk.md`, `browser-ops.md`,
  `post-anatomy.md`, `examples.md` and three templates) now say what
  `tools/linkedin/state.py` writes: `idea_YYYY-MM-DD_NNNN`-style ids,
  `created_date`/`expires`, `thesis`/`url`, 0–5 scores with the tool's weights,
  new records instead of re-appended ones, `metrics_observation` lines,
  `reply_status`, `sweep_stage`, `commenter_context` and the engagement.md class
  ids. Docs only: no tool, router line or autopost rule changed. Where the doc was
  stricter than the tool it was kept (harmful-post delete approval, the 4-post
  positive-signal window read as "last 3", hook reuse "2 of the last 5" and
  "within 5 posts").
- 2026-10-05, round 24 (Personal Crew, R14-X1-D2 and D3): `tools/linkedin/state.py`
  is now as strict as those docs: `add-correction --remedy delete` refuses without
  `--approved` (any severity, `harmful` included) and records `approved` /
  `approved_by`; `rotation-check` fails when none of the last 3 posts is #7 or #8;
  `saturation-check` blocks a hook pattern used in the last 5 posts and warns at 2
  of the last 5; `config_default` (post-anatomy.md H4) joins `HOOK_PATTERNS` and
  state-schema.md 9b. The docs that said otherwise now agree: `engagement.md` §4d
  asks for the delete approval first, severity `number` takes `thread_reply`
  everywhere, and every slug rule and example is dated (`YYYY-MM-DD-<kebab-subject>`).
  Tests: the app's `tests/test_r24_picks.py`. No router line or autopost rule changed.
- `references/install.md` is not quite verbatim: its install command reads
  `sh skills/external-skills/ego-browser/scripts/install.sh` (the agents
  repository's path), where upstream main reads `sh skills/ego-browser/scripts/install.sh`
  (read 2026-10-01). The router names the right command. The next refresh
  restores the upstream line. Every other vendor file is unchanged.

- 2026-10-12 (Personal Crew): **site-pack completeness pass**. Two packs added
  from live passes: `references/sites/sj.md` (SJ, sj.se; the language dialog
  swallows clicks, travellers are not URL state, no "max N changes" filter, the
  results list is complete with no pagination, the home page carries the ticket
  release window) with the `sj_journey` builder; and `references/sites/github.md`
  (repo view, issue list, pull list, repository search; all T0, verified live
  2026-10-12) with `github_repo`, `github_issues`, `github_pulls` and
  `github_search`. `references/sites/README.md` now also indexes LinkedIn via the
  desk. New `tools/sites/new_pack.py` scaffolds a pack, its tier entry and its
  index row, then lints; `tools/sites/lint_pack.py` gained P016 (every pack has an
  index row) and P017 (the index names only existing packs).
  `references/sites/common.md` section 9 writes the capture procedure down, and
  the router (`SKILL.md`) gains section 9 for it. A weekly no-LLM cron
  (`crons/ego_site_packs_health.py`) runs the same lint.
- 2026-10-24 (Personal Crew): added `references/sites/pepe-energy.md`, its ten
  read-only tier actions, the site index row and offline helper
  `tools/sites/pepe_energy.py`. A bounded logged-in pass verified the public and
  account landing pages, 15-month invoice list/detail/download flow, consumption
  history, contact page and electricity contract/power views; it captured selected
  same-origin GET responses privately. No payment, complaint, inspection,
  tariff/power change, bank change or other mutation was made. The helper
  classifies login/2FA/CAPTCHA/empty/changed-DOM states and validates PDF/CSV
  download signatures. Tests are in `tests/test_ego_pepe_energy.py`; the full pack
  lint reports 0 findings.
- 2026-10-27 (Personal Crew): added `tools/repair_discovery_links.py`, a dry-run
  discovery-link repair helper. It repoints only existing symlinks to the guarded
  installed Personal Crew router, retains every original link in a timestamped
  backup with a manifest, refuses real directories, and is run after an Ego Lite
  update when onboarding re-creates vendor discovery links. The local router now
  documents the dry-run, apply and preflight sequence.

- 2026-11-30 (Personal Crew): corrected the YouTube private-playlist reorder
  note to record the already documented top and bottom read-backs, including
  the fixture-library limitation. Arbitrary positions remain unverified.
- 2026-11-30 (Personal Crew): recorded the observed modern YouTube library
  card layout used by the Radar extractor for liked videos and history. The
  read remains viewport-bounded and does not establish list completeness.

## Where the installer and the app write

From `scripts/install.sh` (v1.5) and `references/install.md`: the installer
writes only the app bundle, to `/Applications/ego lite.app` or, as a fallback,
`$HOME/Applications/ego lite.app`, plus a temporary folder under `$TMPDIR`.
Onboarding puts the `ego-browser` command on the PATH, usually in
`$HOME/.local/bin`.

The app also writes its own copy of this skill. The vendor's quick start
(`https://lite.ego.app/document/`, read 2026-10-01) says that on first launch the
app "scans your machine for installed agents and writes the `ego-browser` skill
into their skill directories", including `~/.agents/skills` and
`~/.claude/skills/`; the changelog (`https://lite.ego.app/changelog`, 0.4.4.15)
says agent integrations are re-synced after every browser update. Issue
`https://github.com/citrolabs/ego-lite/issues/393` reports that a stale copy in
another harness folder shadows the new one and "silently fail[s]" on the old API.
The discovery locations on this host are managed symlinks to the installed guarded
router; the vendor's own source remains separate. Preflight warns about unmanaged
copies, compares the vendor files for drift, and refuses to continue with exit 78
when a competing copy can bypass the router. Moving a real directory aside needs
the user's yes. `tools/repair_discovery_links.py` only repoints existing symlinks
and keeps a backup; it refuses real directories.
Before applying a repair plan it also rechecks the planned link targets and
refuses stale plans. This is a pre-application check, not an atomic lock against
another process changing a link during the repair itself.

Three guards make an overwrite or bypass of this folder loud instead of silent:
`tools/preflight_ego_browser.py` stops with exit 78 when `SKILL.md` lacks the
router marker, this folder is a symlink, or an unmanaged second copy is present;
the app's `tests/test_ego_browser.py` fails on the same conditions.

## Known conflicts with the vendor's own pages (read 2026-10-01)

- `https://lite.ego.app/document/en/docs/ego-browser` still documents the
  pre-2.0 helper API (`useOrCreateTaskSpace`, `openOrReuseTab`, `snapshotText`,
  `js()`, `cliLog`, `wait()` and `timeout` in seconds). The bundled v2 API
  reference (`references/api.md`, generated from the package's public API schema)
  is the source used by current recipes and the linter; the legacy helper names
  are not used in the recipes.
- The same page says not to preflight when the user asked for ego-browser. The
  router keeps its preflight, because it also guards against an overwritten router.
- The same page says the runtime reads site learnings from its own skill bundle,
  or from `EGO_BROWSER_AGENT_WORKSPACE`; so this folder's `learnings/` is likely
  not what the runtime reads (inferred from that page; still not checked).

## Refreshing

After `ego-browser upgrade`, find the upgraded vendor folder (the one whose
`SKILL.md` has `name: ego-browser` and no router marker; the preflight's `WARN`
lines name candidates), then from this folder:

```bash
python3 tools/refresh_ego_browser.py --from /path/to/upgraded/ego-browser
python3 tools/refresh_ego_browser.py --from /path/to/upgraded/ego-browser --apply
```

Review the diff against the router, update the version and sha256 rows above (the
tool prints them), then run `python3 -B -m pytest tests/test_ego_browser.py tests/test_ego_linkedin.py tests/test_ego_linkedin_format.py -q`
from the app root.
