# Change log

This is the Personal Crew app's change log. Earlier versions are described in the
consolidation round reports, not here.

## 0.3.3 — 2026-10-12: local curation wakes up; the morning gets an ops kit

- The briefing curator now actually runs: the empty-ORCH_MODEL gap is filled by a launcher outside the app tree (`personal-crew-ops/run-brief.sh`); "why it matters" lines come from the live local LM Studio model instead of deterministic fallbacks.
- `voice-brief`: the gatherer script shipped into the skill (was missing; the skill stopped with "unavailable").
- Operations kit `personal-crew-ops/`: launcher, one-command health check, runbook; scheduled briefs (07:30 Apple / 08:00 news / 08:15 assemble).
- Cron retries now clear the osascript a timed-out bridge attempt leaks (reminders-wedge hygiene).
- Feed repairs, verified in a live production run: the RSS fetcher follows redirects (The Guardian/Business 302s to /uk/business/rss) and takes an optional per-feed `user_agent` — the project sends `personal-crew-briefing/1.0` (Mozilla Hacks 403s the library default UA) while CISA, which 403s custom bot-style UAs, pins `python-httpx`. The Guardian Business URL was also corrected in `interests.yaml`, the file the live fetch path reads (a `source-registry.yaml`-only edit never reaches it).
- `ego-browser`: the preflight accepted its connection marker only on stdout, while Ego Lite 0.5.1.13 relays the node console output on stderr — a working browser bridge read as "not connected, finish onboarding". It now accepts the marker on either stream (verified live: preflight ready/exit 0, plus a Gmail read through the site pack).

## 0.3.2 — 2026-10-05: the radar needs its Codex pin; the LinkedIn store is as strict as its docs

- The research radar's launcher (`crons/protocol-research-breakthrough-radar/bin/run-scan.sh`) exits 78 when `PROTOCOL_CODEX_EXECUTABLE_SHA256` is unset or empty, before it hashes anything. It used to pin whichever `codex` it found first. Set the pin to the `sha256` that `bin/codex-machine-profile.sh` prints, after reviewing it. The radar is still source only and registered nowhere.
- LinkedIn (`vendor-skills/ego-browser/tools/linkedin/state.py`): `add-correction --remedy delete` refuses without `--approved` at every severity, `harmful` included, and records `approved` / `approved_by`. `rotation-check` fails when none of the last 3 posts is #7 or #8 (it was the last 4). `saturation-check` blocks a hook pattern used in the last 5 posts (was 4) and warns at 2 of the last 5 (was 3). `config_default` is a hook pattern id (post-anatomy.md H4).
- The LinkedIn docs agree with each other and with the tool: `engagement.md` asks for the delete approval first; severity `number` takes `thread_reply` everywhere; every slug rule and example is dated (`YYYY-MM-DD-<kebab-subject>`, 61 characters at most). Tests: `tests/test_r24_picks.py`.

## 0.3.1 — 2026-10-04: news rows show the story's real age

- Each news story carries its source's publish date as `published_at` (UTC ISO, or null): RSS `pubDate` / `dc:date`, Atom `published` (else `updated`), YouTube `published`, arXiv `published`. The row's age chip shows it ("5 h ago", "2 d ago"; a future date shows "just now"), and "new this run" / "updated this run" stays only when the source gave no usable date. Brief files from 0.3.0 still load and dedupe the same.

## 0.3.0 — 2026-10-04: the brief artifact reads in about 15 seconds

- The news-brief artifact (`skills/briefing/scripts/render_brief_artifact.py`) opens with a one-line verdict ("2 items need attention · start with …", or "Nothing urgent · …") and a counts line: current updates, needs attention, new, updated, videos, leads, and Barcelona's temperature and rain window. A jump bar and the category filter follow.
- Tabs are gone. The sections come in a fixed order: Needs attention, News, Local, Economy, Weather, YouTube, Changes since previous, Leads. Each story is listed once, in the first section that claims it, and keeps its overall rank, so the top items come first.
- One row per item: title, source, age, a link, and "Why it matters" (or the evidence label when no model line was made). The summary, the evidence, the change state and, for an updated story, what it said before sit collapsed under the row. A YouTube row's age comes from its publish date; a news row shows "new this run" or "updated this run", because the brief payload carries no publish date.
- Research Studio look ("Pearl / Fieldwork" palette) in light and dark: Auto follows `prefers-color-scheme`, and a Theme button cycles Auto, Light and Dark and remembers the choice. Phone reader at 480 px and below.
- Still one self-contained file: inline CSS from `assets/brief-theme.css`, system fonts, no CDN, fonts or remote assets. The page reads without its script, which only adds the theme toggle, Expand all / Collapse all and the category filter. A link that is not http(s) is shown as "no link" instead of being clickable.
- No field was dropped: `skills/briefing/tests/test_brief_artifact_redesign.py` renders `assets/fixtures/sample-brief.json` through the 0.2.0 renderer (frozen in `tests/fixtures/legacy_render_brief_artifact_v12.py`) and the new one and checks that every field, input string and link the old page showed is on the new page. `tests/test_brief_artifact_panel.py` checks the panel's last-brief preview still reads that file.
- The data path, the publish guard (`news-brief` tag only) and the curation budget are unchanged.
