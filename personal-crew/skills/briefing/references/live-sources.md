# Live sources, YouTube, GitHub and the dashboard artifact

Moved from SKILL.md on 2026-10-01 (R12-B). Corrections made in R12 are marked
`(R12)`. Historical YouTube feed and caption instructions below were superseded
on 2026-11-29: every current YouTube read goes through Ego Lite via Laya, and
automatic caption retrieval is disabled.

## Live sources and the dashboard artifact (2026-09-13)


The live collector now reads two more sources, both keyless and cookieless:

- **YouTube** (`scripts/engine/brief/fetchers/youtube.py`) — current reads go
  through `laya.sh ego-read` into Ego Lite's YouTube site pack. The collector
  accepts a supplied channel ID, `@handle`, or YouTube channel URL and keeps only
  bounded rows visible on the currently verified page. Results are marked
  partial; absent fields stay unknown. It does not resolve IDs through a second request, read Atom feeds, call YouTube/Google APIs, scrape hidden page data, or
  download captions. Transcripts are manually supplied from visible, creator-
  provided, or otherwise authorized text.
- **Reddit** (`scripts/engine/brief/fetchers/reddit.py`) — subreddit Atom listings
  (`/r/<sub>/top.rss`). The `.json` endpoints are 403 without a key, and the
  keyless lane rate-limits hard, so requests are spaced and a 429 stops retries
  for that feed until the next run. Failed reads are reported separately from
  empty feeds, and successful subreddit results remain available as leads.

Reddit is configured under `feeds.reddit` in `config/interests.yaml`. The
YouTube channel list is kept in the user's channel file below; YouTube is no
longer a feed source. Reddit threads are leads, not news (Leads, below).

**Verification label.** YouTube items carry `verified_ego_visible_page` only
when Ego Lite/Laya confirms the expected current YouTube page and returns visible
rows. This label means page provenance, not a complete result set, current
account identity, or independent fact corroboration. Every result remains
partial and links back to its exact YouTube page.

Channel scans diffs bounded visible video rows; dates, view counts and transcript
availability remain unknown when they are not shown on the verified page.

**Ranking note (R12).** `rank_items` scores by the `topics` keyword lists. Since the
`model_releases` topic was added, those lists do contain modern model and lab names
(GPT, Gemini, Claude, DeepSeek, Qwen, DeepMind and others), and
`tests/test_ranking_keywords.py` pins that. A YouTube video can still lose the
*news* cut to RSS items. The dedicated YouTube view is the artifact's YouTube section,
not the news ranking.

**The dashboard artifact.** `scripts/render_brief_artifact.py` renders one
self-contained HTML document (theme in `assets/brief-theme.css`; layout 0.3.0): a
one-line verdict and a counts line, then fixed sections -- Needs attention, News,
Local, Economy, Weather, YouTube, Changes since previous, Leads -- with one row per
item (title, source, age, link, why it matters) and the detail collapsed under it.
Light and dark: Auto follows `prefers-color-scheme`; the Theme button picks Light
or Dark. `run_brief.py` calls it in `--publish` mode after every
run, so the artifact follows the brief; publishing is best-effort and never fails
the run. A sample page built from `assets/fixtures/sample-brief.json` is covered by
`tests/test_brief_artifact_redesign.py`.

- On demand (R12: the target is `news-brief`, and the renderer refuses any artifact
  whose `meta.json` lacks the `news-brief` tag. The old default `daily-brief` is
  Luis's WORK Daily brief on the Windows host.):
  `python scripts/render_brief_artifact.py --publish $HOME/.kiro/crew/artifacts/news-brief`
- **Phone reader.** At 480px and below, text and tap targets enlarge, each row stacks its link under
  the title, and the jump bar and category filter scroll horizontally without page overflow. Rows
  start collapsed on every screen.
- **Playback is not possible inside the artifact.** The dashboard strips
  `<iframe>` at the sanitizer level (`rehypeSanitize`) and its CSP restricts
  `frame-src`, so an embedded player cannot load. Every video row links out
  instead ("Watch ↗").
- **The render is wall-clock bounded.** `--time-budget` (default 1500 s;
  `run_brief.py` passes 1500 s with a 1600 s subprocess backstop) caps total
  model-curation time. Once the budget is spent, `LocalCurator` returns
  immediately and the remaining items use the deterministic fallback, so a slow
  or wedged model can never make a render hang -- it publishes `[time-capped]`
  instead. Progress is printed per item (`[news] n/N`, `[youtube] n/N`, flushed),
  so a long run is observable rather than a black box.
- **Feed markup never reaches the reader.** Source titles and summaries routinely
  carry inline HTML (e.g. a styled `<span>`); `engine/brief/textutil.strip_html`
  strips tags and unescapes entities in the fetchers, and the renderer applies it
  again defensively, so no `<span style=...>` is ever shown as literal text.

**One-command channel scan** (Ego Lite and Laya required; no feed or caption downloader):

```bash
python scripts/youtube_scan.py scan "@intheworldofai" \
    --state data/youtube-state.json --limit 5
```

It reads the visible channel page through Ego Lite via Laya, diffs bounded visible
video rows against the state file, and writes only to the state path you name.
Missing captions and publish dates remain missing rather than inferred.

(R13) Omit the channel to scan every enabled channel in the channel file:
`python scripts/youtube_scan.py scan --state data/youtube-state.json`.

## YouTube channels and "interesting news" extraction (R12)

- **Channels** (R13) live in the user's file `<app>/data/briefing/youtube-channels.json`
  (schema `references/youtube-channels.schema.json`, shared with the dashboard's
  channel page). The first run seeds it from the `youtube` entries of
  `config/source-registry.yaml`; after that **the file is the list**, so a channel
  Luis removed never comes back. Each entry has a handle or a channel id, no
  duplicates, at most 100. A missing or broken file falls back to the registry
  defaults with a warning and is never overwritten. Writes are atomic. The fetch
  retains only identifiers the user or a visible result supplied. It never
  caches IDs inferred through feeds or a second lookup. Only `run_brief.py` seeds the file; the renderer and
  `youtube_scan.py` only read it.
  Enabled (Luis, 2026-10-01, R12-B-D2): `@intheworldofai` (`UC2WmuBuFq6gL08QYG-JjXKw`),
  `@aiexplained-official` and `@TwoMinutePapers` (ids resolved on the Mac).
  Yannic Kilcher and Dwarkesh Patel stay `candidate` (seeded switched off).
- **Transcripts** are manual-only. Open the selected video in Ego Lite and use
  YouTube's visible transcript panel, or provide creator-provided, authorized, or
  user-supplied timestamped text. Radar and Briefing do not call caption APIs,
  download media/captions, or run `yt-dlp`.
- **Takeaways**: when a local model is reachable, `curate.LocalCurator` condenses
  the transcript (no tools). Otherwise `extract_highlights` scores each sentence on
  concrete information (numbers, model names, release and benchmark verbs) plus 2
  per `topics` keyword hit, and drops channel housekeeping such as subscribe,
  sponsor or Discord asks. `attach_transcript` is the one place that decision is
  made.

## GitHub (R12)

- **Trending** (`feeds.github_trending`): `mode: stars_gained` (default) reads the
  public github.com/trending page and ranks by stars **gained** `since`
  (daily/weekly/monthly), any repo age. Use `languages` for language pages, `""`
  for all. `mode: new_repos` is the Search API: repos created in `since_days`, by
  total stars, labelled "New repository", never "trending". The page has no feed,
  so it is one plain GET with no login. A page the parser cannot read yields no
  items and a `source_empty` warning. (R13, R12-B-D1) **One plain read-only GET
  per run**: only the first `languages` entry is read, and extra entries raise
  `github_trending_one_get_per_run:` instead of extra requests.
- **Releases** (`feeds.github_releases.repos`): each repo's public `releases.atom`.
  The list matches ego-browser's LinkedIn discovery §1a, and
  `tests/test_source_registry.py` fails if that list gains a repo the registry lacks.

## Dedupe across days (R12)

`run_brief.py` hides a story already shown in **any** run in the last 7 days
(`engine/brief/history.py`), not just the previous one. Each run file keeps only
what it showed, so comparing with one run made unchanged stories reappear every
other run. A story whose title or summary changed shows as `updated`.

## Discover mode: find good sources on a topic (R12)

Trigger: "find good sources on X", "what should I follow for X".

1. Search read-only (`web_search`, `web_fetch`) for feeds, channels, repos and
   blogs on X. Write what you found to a JSON list of
   `{name, url, snippet, fetch?, feed_url?, handle?, last_post?}`.
2. `python scripts/discover_sources.py score --topic "X" --candidates found.json`
   scores each 0-10: relevance (3), fetchability (3: a feed or API beats a page,
   a page beats a login), authority (2), freshness (2). It excludes anything
   already in the registry and proposes 6 or more.
3. Show Luis the table. **Add nothing without his yes.**
4. On his yes:
   `python scripts/discover_sources.py add --candidates found.json --url <url> --category <cat> --approved "<his words>"`.
   It appends the entry with the approval recorded and prints the exact
   `interests.yaml` lines to add for a feed. Without `--approved` it refuses.
5. On the dashboard panel, accepting a proposal writes it to
   `source-overrides.json` instead (below); that click is his yes.

## Source switches and added sources (R13 F addendum)

Luis's file `<app>/data/briefing/source-overrides.json` (schema
`references/source-overrides.schema.json`, fixture
`tests/fixtures/source-overrides.json`) is written by the dashboard panel and
only read by the brief (`engine/brief/source_overrides.py`). Every run merges it
in memory; `config/` is never changed, so the registry drift test never sees it.

- **`toggles`** `{registry id: true|false}` switch what the run reads: a feed, a
  release repo, a subreddit, a whole block (`hackernews`, `arxiv`,
  `github-trending`, `hf-models`) or a collector (still not fetched without its
  live capture). An unknown id, a non-boolean, turning on an `unavailable`
  source, a `manual` source (no fetcher) and any YouTube id are ignored with a
  `source_override_*` warning. Channels stay in `youtube-channels.json`.
- **`added`**: at most 200 `{id: luis-<slug>, name, category, kind, url,
  enabled, added_at}`. Public https only (no credentials, local names, private
  IP literals or youtube.com; DNS is not checked), a registry category other
  than `youtube`, and no URL already in the registry or added before (a GitHub
  repo counts once). A bad entry is skipped with a `source_added_ignored:`
  warning; the rest applies. `rss`/`atom` go through the RSS loop (health key
  `rss:<id>`), `github_releases` joins the release repos, `web` is one GET of
  the page keeping same-host links under its path (`lab_news` collector, health
  key `collector:<id>`, no capture needed). `community` sources are leads.
  All of them count toward the 3-failure health rule.
- A missing file, bad JSON or a wrong top-level shape means registry defaults
  plus a `source_overrides_missing` / `source_overrides_invalid` warning.
- For the panel: `describe_sources()` (every source, whether it can be
  switched, its state), `entry_from_proposal()` + `add_source()` (a Discover
  proposal accepted), `validate()` and `write_atomic()` (whole valid files only).

## Leads (R13, R12-B-D4)

`references/sources.md` §3.9: aggregation and social sources are leads only.
`engine/brief/leads.py` routes to **Leads** every Reddit item, every forum thread
URL (Reddit, a Hacker News `item?id=` page, a Lobsters `/s/` page; an aggregator
item that links to the article is the article) and every source marked
`lead: true` in the registry (link blogs and digests). Leads are quarantined, then
kept out of ranking and out of verification (a lead never corroborates). They are
returned under `brief.leads` in the run JSON with a `use: lead only` note, shown in
the artifact's **Leads** section, and never written into the composed markdown.

## Registry collectors (R13: G10 AI labs, G11 newsletters, G12 HF daily papers)

A registry source with a `collector` (`rss`, `hf_daily_papers`, `hf_org`,
`lab_news`) is read by `engine/brief/fetchers/collectors.py` with one plain GET.
Their parsers were written offline, so **every one is `candidate`**:
Anthropic's news index (`lab_news`), DeepSeek, GLM and Kimi releases from their
Hugging Face orgs (`hf_org`), Hugging Face daily papers, and six newsletters.
One becomes `enabled` only after `scripts/capture_live_fixture.py capture <id>
--approved "<Luis's words>"` has saved a live response to
`tests/fixtures/live/` on the Mac, `tests/test_live_fixtures.py` passes against
it, and Luis says yes. `tests/test_source_registry.py` fails on an enabled
collector source with no capture, and the live run refuses to fetch one
(`collector_without_live_fixture:` warning).

Historical note (G13): older versions planned bulk YouTube metadata through
gapi and Atom feeds. That lane is retired. All current YouTube work uses Ego Lite
via Laya, including visible-page briefing reads.

## Source health (R13)

`engine/brief/source_health.py` keeps `<app>/data/briefing/source-health.json`.
Each run records one outcome per source attempted. A source that fails **3 runs
in a row** is marked `unavailable` there and raises
`source_unavailable:<source>:<n>_runs_failed` in the brief warnings and in the
markdown's gap line on every run until it answers again
(`source_recovered:`). It is still fetched every run, never silently dropped;
changing its registry status stays Luis's call.

## Composed markdown and curation (R13: G14, G15)

`run_brief.py` now ends by writing `data/briefs/<date>-<slot>.md`
(`scripts/compose_brief.py`), linted before it is written:

- **Curation (G15).** Each item gets a "why it matters" line from the local
  model when it is reachable (one probe per run, `--curate-budget` seconds, and
  only numbers the source itself states), else the first sentence of the
  source's own summary that carries a consequence. The JSON records
  `why_source` (`model`, `summary` or `none`) and `brief.curation`. Video
  takeaways are still made by the renderer, which re-reads the transcripts.
- **Composition (G14).** Sections come from the registry in its order and caps;
  only external sections are filled, and local ones are named in one gap line.
  An item with no consequence, or one the linter rates ERROR, is cut and counted.
  The night brief takes no new external items. The word budget is enforced by
  cutting the lowest-ranked items.
