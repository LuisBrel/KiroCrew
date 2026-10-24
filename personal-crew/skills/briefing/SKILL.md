---
name: briefing
description: >
  Three daily briefings assembled from configurable sources — morning (plan the
  day), afternoon (course-correct), night (close the day and set up tomorrow).
  Covers AI news and labs, research (arXiv, Hugging Face), GitHub trending and
  releases, the YouTube channels Luis set (transcripts reduced to the news in
  them), tech, security, world, economy and local news, plus inbox, calendar and
  task state when an adapter is available. Use for: "morning brief", "afternoon
  brief", "night brief", "what's my day look like", "catch me up", "what
  happened while I was asleep", "what's trending", "what's new on GitHub",
  "scan my YouTube channels", "find good sources on X", "what should I focus
  on", "end of day wrap", "weekly review", "add a section to my brief", "change
  what's in my morning brief". Also use to set up or reconfigure a recurring
  briefing.
---

# Brief Desk

Three briefs a day from one engine; the composition is **data, not code**. The
output standard: **the user reads it once, top to bottom, without scrolling back —
and it tells them at least one thing they would have missed.**

Before anything else, read `references/operating-rules.md`. It holds the provider
lifecycle boundary, the section registry, the five gates, formatting, the fan-out
budget and the failure modes, all verbatim from the pre-R12 SKILL.md.

## The three briefs

Each has a distinct job. Do not blur them — a night brief that reads like a
morning brief is the most common failure of this skill.

| Brief | Question it answers | Tense | Ends with |
|---|---|---|---|
| **Morning** | "What matters today, and what do I do first?" | Forward | One named first action |
| **Afternoon** | "Is today still going to plan, and what changed?" | Present | What to drop or reschedule |
| **Night** | "What actually happened, and what does tomorrow need?" | Past → forward | Tomorrow's single priority + what to stop thinking about |

**Length is a hard budget, not a target.** Morning ≤ 400 words. Afternoon ≤ 200.
Night ≤ 350. Over budget means cut items, never shrink the analysis on the items
that survive — three items with consequences beat nine headlines. The script
enforces this. It is `scripts/brief.py lint`. Composition and section order are in
`references/compositions.md`.

## Modes

| Mode | Trigger | Load |
|---|---|---|
| **A. Assemble** | "morning/afternoon/night brief", "catch me up" | `references/compositions.md` → `references/sources.md` |
| **B. Configure** | "add a section", "change my brief", first run | `references/registry.md` |
| **C. Deep dive** | "tell me more about item 3" | `references/sources.md` §8 |
| **D. Review** | "weekly review", "what did I actually do" | `references/review.md` |
| **E. Schedule** | "send me this every morning" | `references/scheduling.md` (runbook only: this app registers no cron) |
| **F. YouTube** | "scan my channels", "what's new on <channel>" | `references/live-sources.md` (YouTube) |
| **G. GitHub** | "what's trending", "new releases" | `references/live-sources.md` (GitHub) |
| **H. Discover** | "find good sources on X" | `references/live-sources.md` (Discover mode) |
| **Engine** | Live fetch → quarantine → rank → dedupe → JSON + slot markdown (`scripts/run_brief.py`) | `references/news-brief-engine.md` |

## Where things live

- `config/interests.yaml` holds what the live brief fetches (`feeds`) and how it
  ranks (`topics`, `muted_terms`, `ranking`).
- `config/source-registry.yaml` is **the one source map**: every source with its
  category, fetch method, cadence and status (`enabled`, `manual`, `candidate` or
  `unavailable`). ego-browser's LinkedIn Discovery reads the same map.
  `tests/test_source_registry.py` keeps it in step with `interests.yaml` and with
  that skill's discovery §1a.
- `state/` (git-ignored) holds the section registry `config.json`, `profile.md`
  and `seen.jsonl`. `brief.py` finds it from its own location, not from the
  working directory.
- The app's `data/briefs/` (git-ignored) holds the engine's JSON runs, the
  composed `<date>-<slot>.md` (`scripts/compose_brief.py`) and the arXiv
  candidate lists. `data/briefing/` holds the user's YouTube channel list
  (`youtube-channels.json`, schema `references/youtube-channels.schema.json`),
  his source switches and added sources (`source-overrides.json`, schema
  `references/source-overrides.schema.json`) and `source-health.json`.
- Forum threads and digests are **leads**: never ranked, never cited, never in
  the markdown (`references/live-sources.md`, Leads).
- `references/conventions.md` holds Gate P, the evidence words, the schema rules,
  the adapter ladder (Rungs 1-4) and orchestrator judgment.

## First run

```bash
python scripts/brief.py init
```

This writes `state/config.json` and `state/profile.md`. Read both at the start of
every brief. If `state/profile.md` is missing, ask the five questions in
`assets/templates/profile.md` first. A brief tuned to nobody is a newsletter.

## Non-negotiables (full text in `references/operating-rules.md`)

- **Gate 1, freshness:** every item carries a source and an as-of date.
  `seen.jsonl`, and in the engine the 7-day run history, stop repeats.
- **Gate 2, signal:** every item states a consequence. An item scoring under 3/6
  does not appear.
- **Gate 3, lint:** `python scripts/brief.py lint state/briefs/<date>-<slot>.md`
  must exit 0.
- **Gate 4, no invented facts, ever.** An unreachable source prints `unavailable`.
- **Gate 5, nothing outbound.** A brief is read-only; it may only propose actions.
- Every section degrades independently and names its gap with the rung it reached.
- Sources are read only through free public feeds and APIs: RSS, Atom, the arXiv
  API, the GitHub API and `releases.atom`, YouTube channel feeds, and gapi for bulk
  YouTube metadata (rule W9-D2). A public page with no feed gets one plain GET.
  ego-browser site packs are only for pages that need a login or a rendered
  browser. Google Scholar is never a feed source: read it by hand or through
  ego-browser, at a person's pace.
- **Never add a source without Luis's yes.** Discover mode proposes;
  `discover_sources.py add` refuses without `--approved "<his words>"`.
- The dashboard artifact is `news-brief`. The renderer refuses any artifact
  without that tag, so it can never overwrite another job's artifact.

## Commands

```bash
python scripts/run_brief.py [SLOT]                       # live run -> data/briefs/<date>-<slot>.json + .md
python scripts/compose_brief.py data/briefs/<file>.json  # re-compose the slot markdown
python scripts/capture_live_fixture.py list              # collector candidates and their captures
python scripts/arxiv_triage.py                           # arXiv abstracts pre-ranked for reading
python scripts/youtube_scan.py scan --state data/youtube-state.json --transcripts
python scripts/discover_sources.py score --topic "X" --candidates found.json
python scripts/render_brief_artifact.py --publish $HOME/.kiro/crew/artifacts/news-brief
python scripts/brief.py self-test                        # 117 linter/registry cases
python -m pytest tests -q                                # offline; no network in any test
```

All engine commands need the app's `lib/agent-core` and `lib/sloplib`. They stop
with a message naming the path if those are missing. The interpreter needs PyYAML,
httpx, feedparser and pydantic-settings; transcripts also need `yt-dlp` on PATH.

## Runtime Python

The gateway Python is not assumed to contain briefing packages. Bootstrap the
app-owned dependency profile once with the KiroCrew Python, then invoke every
briefing engine command through the launcher:

```bash
"${KIROCREW_RUNTIME_PYTHON:-python3}" ../../scripts/bootstrap_runtime.py install
"${KIROCREW_RUNTIME_PYTHON:-python3}" ../../scripts/bootstrap_runtime.py check
../../scripts/personal_python.sh scripts/run_brief.py
```

Installed trees live under the app's preserved
`data/.deps/briefing/<lock-hash>/`; the exact package versions come from
`scripts/requirements-briefing.lock`, and `current` is a relative symlink
switched atomically. Installation is an explicit network action. `check` is
offline, fails if the lock is missing, verifies its hash and imports, and exits
non-zero rather than silently using a partial environment.
