"""Offline tests for round 13 (R13-F): one class per decision or gap.

No network: HTTP is replaced by stubs, every file goes to a temp dir, and the
local model is a fake object.
"""

from __future__ import annotations

import asyncio
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

from app_paths import use_agent_core  # noqa: E402

try:
    use_agent_core()
except RuntimeError as exc:  # the engine needs the app's lib/
    raise unittest.SkipTest(str(exc))

import brief as brief_lint  # noqa: E402
import compose_brief  # noqa: E402

from engine.brief import source_health  # noqa: E402
from engine.brief.embedder import DeterministicEmbedder  # noqa: E402
from engine.brief.engine import HeuristicQuarClient  # noqa: E402
from engine.brief.fetchers import collectors  # noqa: E402
from engine.brief.fetchers.base import FetchedItem  # noqa: E402
from engine.brief.fetchers.hf_daily_papers import parse_daily_papers  # noqa: E402
from engine.brief.fetchers.lab_news import parse_news_index  # noqa: E402
from engine.brief.leads import is_forum_thread, is_lead, split_leads  # noqa: E402
from engine.brief.pipeline import run_brief_pipeline  # noqa: E402

FEEDPARSER = importlib.util.find_spec("feedparser") is not None
NOW = datetime.now(timezone.utc)


def _item(url: str, title: str, *, source_type: str = "rss", **raw) -> FetchedItem:
    return FetchedItem(source_type=source_type, source_ref=url, title=title,
                       text=f"{title}\n\nA body about {title} with enough words to digest.",
                       links=[(title, url)], raw={"published_at": NOW.isoformat(), **raw})


def _settings():
    return mock.Mock(default_lat=41.39, default_lon=2.17, tz="Europe/Madrid")


# ------------------------------------------------------------------ D1
class TrendingOneGetTest(unittest.TestCase):
    """R12-B-D1: github.com/trending is read with ONE plain GET per run, mode stars_gained."""

    def test_config_keeps_stars_gained_and_one_language(self) -> None:
        import yaml

        gh = yaml.safe_load((SKILL / "config" / "interests.yaml").read_text(encoding="utf-8"))["feeds"]["github_trending"]
        self.assertEqual(gh["mode"], "stars_gained")
        self.assertEqual(len(gh["languages"]), 1)

    def test_extra_languages_are_not_fetched(self) -> None:
        from engine.brief import live

        calls: list[list[str]] = []

        async def fake_page(*, since, languages, max_items):
            calls.append(list(languages))
            return []

        async def no_weather(*_a, **_k):
            raise OSError("offline")

        config = {"feeds": {"rss": [], "hackernews": {"enabled": False}, "arxiv": {"enabled": False},
                            "github_trending": {"enabled": True, "mode": "stars_gained",
                                                "languages": ["", "python", "rust"]}}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "interests.yaml"
            path.write_text(json.dumps(config), encoding="utf-8")
            with mock.patch.object(live, "fetch_github_trending_page_live", fake_page), \
                    mock.patch.object(live, "fetch_weather_live", no_weather):
                out = asyncio.run(live.collect_live_brief_inputs(settings=_settings(), interests_path=path))
        self.assertEqual(calls, [[""]])
        self.assertIn("github_trending_one_get_per_run:2_extra_languages_ignored", out.warnings)
        self.assertEqual(out.source_outcomes["github_trending"], "ok")


# ------------------------------------------------------------------ D2 (live wiring)
class RedditHealthWiringTest(unittest.TestCase):
    def test_partial_failure_is_visible_and_other_leads_are_retained(self):
        from engine.brief import live

        async def reddit(_subs, **kwargs):
            kwargs["on_subreddit"]("missing", "error:http_404")
            kwargs["on_subreddit"]("available", "ok")
            return [_item("https://reddit.com/r/available/comments/a/b/", "A lead", source_type="reddit")]

        async def no_weather(*_args, **_kwargs):
            raise OSError("offline")

        config = {"feeds": {"rss": [], "hackernews": {"enabled": False}, "arxiv": {"enabled": False},
                            "github_trending": {"enabled": False},
                            "reddit": {"enabled": True, "subreddits": ["missing", "available"]}}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "interests.yaml"
            path.write_text(json.dumps(config), encoding="utf-8")
            with mock.patch.object(live, "fetch_reddit_live", reddit), \
                    mock.patch.object(live, "fetch_weather_live", no_weather):
                out = asyncio.run(live.collect_live_brief_inputs(settings=_settings(), interests_path=path))
        self.assertEqual(out.source_outcomes["reddit"], "error:partial_or_unavailable")
        self.assertEqual(out.source_outcomes["reddit:missing"], "error:http_404")
        self.assertEqual(out.source_outcomes["reddit:available"], "ok")
        self.assertIn("reddit_unavailable:missing:error:http_404", out.warnings)
        self.assertNotIn("source_empty:reddit", out.warnings)
        self.assertTrue(is_lead(out.items[0]))


class ChannelFileDrivesTheFetchTest(unittest.TestCase):
    """The configured channel file drives visible Ego reads without inferring IDs."""

    def test_research_can_skip_youtube_without_changing_the_saved_configuration(self) -> None:
        from engine.brief import live
        async def no_weather(*_args, **_kwargs):
            raise OSError("offline")
        config = {"feeds": {"rss": [], "hackernews": {"enabled": False}, "arxiv": {"enabled": False},
                            "github_trending": {"enabled": False}, "youtube": {"enabled": True}}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "interests.yaml"
            original = json.dumps(config)
            path.write_text(original, encoding="utf-8")
            with mock.patch.object(live, "fetch_youtube_live", side_effect=AssertionError("YouTube must not run")), \
                    mock.patch.object(live, "fetch_weather_live", no_weather):
                out = asyncio.run(live.collect_live_brief_inputs(settings=_settings(), interests_path=path, include_youtube=False))
            self.assertEqual(path.read_text(encoding="utf-8"), original)
        self.assertIn("youtube_skipped:separate_radar_lane", out.warnings)

    def test_enabled_channels_are_fetched_without_caching_inferred_ids(self) -> None:
        from engine.brief import live

        seen: dict = {}
        resolved = "UC" + "X" * 22

        async def fake_youtube(channels, **kwargs):
            seen["channels"] = list(channels)
            for target in channels:
                kwargs["on_channel"](target, resolved if target.startswith("@") else target, "ok")
            return []

        async def no_weather(*_a, **_k):
            raise OSError("offline")

        config = {"feeds": {"rss": [], "hackernews": {"enabled": False}, "arxiv": {"enabled": False},
                            "github_trending": {"enabled": False},
                            "youtube": {"enabled": True, "transcripts": False}}}
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config"
            cfg.mkdir()
            (cfg / "interests.yaml").write_text(json.dumps(config), encoding="utf-8")
            (cfg / "source-registry.yaml").write_text(
                (SKILL / "config" / "source-registry.yaml").read_text(encoding="utf-8"), encoding="utf-8")
            channels = Path(tmp) / "data" / "briefing" / "youtube-channels.json"
            with mock.patch.object(live, "fetch_youtube_live", fake_youtube), \
                    mock.patch.object(live, "fetch_weather_live", no_weather):
                out = asyncio.run(live.collect_live_brief_inputs(
                    settings=_settings(), interests_path=cfg / "interests.yaml", youtube_channels_path=channels))
            doc = json.loads(channels.read_text(encoding="utf-8"))
        self.assertEqual(seen["channels"], ["UC2WmuBuFq6gL08QYG-JjXKw", "@aiexplained-official", "@TwoMinutePapers"])
        self.assertIn("youtube_channels_seeded_from_registry", out.warnings)
        cached = {e["handle"]: e["channel_id"] for e in doc["channels"]}
        self.assertIsNone(cached["@aiexplained-official"], "page reads do not infer or cache channel IDs")
        self.assertIsNone(cached["@TwoMinutePapers"], "page reads do not infer or cache channel IDs")
        self.assertIn("youtube:@intheworldofai", out.source_outcomes)
        self.assertIn("youtube:@aiexplained-official", out.source_outcomes)


# ------------------------------------------------------------------ D4
class LeadsTest(unittest.TestCase):
    """R12-B-D4: forum threads are leads (sources.md §3.9): never ranked, never cited."""

    def test_forum_thread_rules(self) -> None:
        self.assertTrue(is_forum_thread("https://www.reddit.com/r/LocalLLaMA/comments/abc/x/"))
        self.assertTrue(is_forum_thread("https://news.ycombinator.com/item?id=1"))
        self.assertTrue(is_forum_thread("https://lobste.rs/s/abc123/some_thread"))
        self.assertFalse(is_forum_thread("https://news.ycombinator.com/news"))
        self.assertFalse(is_forum_thread("https://example.com/the-article"))  # HN/Lobsters link items are the article
        self.assertTrue(is_lead(_item("https://example.com/a", "digest", lead=True)))
        self.assertTrue(is_lead(_item("https://www.reddit.com/r/x/1", "post", source_type="reddit")))
        self.assertFalse(is_lead(_item("https://github.com/a/b/releases/tag/v1", "release")))

    def test_pipeline_keeps_leads_out_of_the_news_ranking(self) -> None:
        news_item = _item("https://github.com/vllm-project/vllm/releases/tag/v1", "vllm-project/vllm v1 release")
        thread = _item("https://www.reddit.com/r/LocalLLaMA/comments/1/llm/", "Thread about an LLM release",
                       source_type="reddit", subreddit="LocalLLaMA", provider="reddit")
        hn_page = _item("https://news.ycombinator.com/item?id=42", "Ask HN: LLM inference costs")
        digest = _item("https://example.com/weekly-ai", "Weekly AI digest of LLM news", lead=True,
                       feed_label="Last Week in AI")
        out = run_brief_pipeline(quar_client=HeuristicQuarClient(), embed_client=DeterministicEmbedder(),
                                 fetched_items=[news_item, thread, hn_page, digest])
        refs = {n.source_ref for n in out.news}
        lead_refs = {lead["source_ref"] for lead in out.leads}
        self.assertNotIn(thread.source_ref, refs)
        self.assertNotIn(hn_page.source_ref, refs)
        self.assertNotIn(digest.source_ref, refs)
        self.assertEqual(lead_refs, {thread.source_ref, hn_page.source_ref, digest.source_ref})
        self.assertEqual({lead["seen_on"] for lead in out.leads},
                         {"r/LocalLLaMA", "news.ycombinator.com", "Last Week in AI"})
        self.assertTrue(all(lead["use"].startswith("lead only") for lead in out.leads))
        payload = json.loads(out.to_json())
        self.assertEqual(len(payload["leads"]), 3)
        self.assertTrue(all("score" not in lead for lead in payload["leads"]), "a lead is never ranked")

    def test_split_preserves_order(self) -> None:
        a, b, c = (_item("https://x.org/1", "a"), _item("https://reddit.com/r/x/2", "b"), _item("https://y.org/3", "c"))
        self.assertEqual(split_leads([a, b, c]), ([a, c], [b]))

    def test_leads_never_reach_the_markdown_and_have_a_tab(self) -> None:
        result = _result(news=[], leads=[{"source_ref": "https://www.reddit.com/r/x/1", "title": "Thread: model X is faster",
                                          "seen_on": "r/x", "use": "lead only"}])
        text, stats = compose_brief.compose_slot(result, "morning", sections=brief_lint.default_sections(),
                                                 word_budget=dict(brief_lint.WORD_BUDGET))
        self.assertNotIn("reddit.com", text)
        self.assertEqual(stats["leads_kept_out"], 1)
        import render_brief_artifact as renderer

        html = renderer._leads_panel(result["brief"])
        self.assertIn("Leads only.", html)
        self.assertIn("Thread: model X is faster", html)


# ------------------------------------------------------------------ D5 + S3
class DeletedModulesAndRenameTest(unittest.TestCase):
    def test_dead_modules_are_gone_and_unreferenced(self) -> None:
        engine = SCRIPTS / "engine" / "brief"
        for name in ("composer.py", "papers.py", "weather_tool.py"):
            self.assertFalse((engine / name).exists(), name)
        pattern = re.compile(r"engine\.brief\.(?:composer|papers|weather_tool)\b|from \.(?:composer|papers|weather_tool)\b"
                             r"|save_relevant_papers|make_weather_tool|compose_brief_markdown")
        offenders = [p.name for p in SCRIPTS.rglob("*.py") if pattern.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(offenders, [])

    def test_agents_root_was_renamed_to_app_paths(self) -> None:
        self.assertFalse((SCRIPTS / "agents_root.py").exists())
        legacy = "from " + "agents_root import"
        offenders = [p.name for p in [*SCRIPTS.rglob("*.py"), *(SKILL / "tests").glob("*.py")]
                     if legacy in p.read_text(encoding="utf-8")]
        self.assertEqual(offenders, [])
        import app_paths

        self.assertEqual(app_paths.YOUTUBE_CHANNELS_PATH.relative_to(app_paths.APP_ROOT).as_posix(),
                         "data/briefing/youtube-channels.json")


# ------------------------------------------------------------------ G15
class FakeCurator:
    def __init__(self, lines):
        self.lines = dict(lines)

    def why_it_matters(self, title, summary):
        return self.lines.get(title)


class CurateNewsTest(unittest.TestCase):
    def test_model_line_when_grounded_else_the_source_sentence(self) -> None:
        news = [
            {"title": "Model A", "summary": "Model A ships 32k context. It is cheaper than B for long prompts."},
            {"title": "Model B", "summary": "Model B launched. Nothing else said."},
            {"title": "Model C", "summary": "Model C costs $2 per 1M tokens, which means batch jobs get cheaper."},
            {"title": "Model D", "summary": "Plain headline only."},
        ]
        curator = FakeCurator({"Model A": "It changes the cost of long prompts for you.",
                               "Model C": "It is 40% cheaper than last year."})  # 40% is not in the source
        counts = compose_brief.curate_news(news, curator)
        self.assertEqual([n["why_source"] for n in news], ["model", "none", "summary", "none"])
        self.assertEqual(news[0]["why"], "It changes the cost of long prompts for you.")
        self.assertEqual(news[2]["why"], "Model C costs $2 per 1M tokens, which means batch jobs get cheaper.")
        self.assertEqual(counts, {"model": 1, "summary": 1, "none": 2})

    def test_without_a_model_the_picker_runs(self) -> None:
        news = [{"title": "T", "summary": "The release drops CUDA 11.8 wheels, so your old images break."}]
        compose_brief.curate_news(news, None)
        self.assertEqual(news[0]["why_source"], "summary")

    def test_insufficient_source_summary_never_reaches_the_model(self) -> None:
        curator = mock.Mock()
        news = [{"title": "So, I rewrote my game in C3", "summary": "Comments"}]
        counts = compose_brief.curate_news(news, curator)
        curator.why_it_matters.assert_not_called()
        self.assertEqual(news[0]["why"], "")
        self.assertEqual(news[0]["why_source"], "none")
        self.assertEqual(counts["none"], 1)

    def test_picker_skips_hype_and_titles(self) -> None:
        self.assertIsNone(compose_brief.pick_consequence("This breakthrough changes the game for you all.", ""))
        self.assertIsNone(compose_brief.pick_consequence("Same as the title.", "Same as the title."))
        self.assertEqual(compose_brief.pick_consequence("Intro line here. It requires Python 3.12 from now on."),
                         "It requires Python 3.12 from now on.")


# ------------------------------------------------------------------ G14
def _news(title, url, why, *, category="", source_type="rss", why_source="summary"):
    return {"title": title, "source_ref": url, "summary": why, "why": why, "why_source": why_source,
            "category": category, "source_type": source_type, "verification": "verified_curated_feed"}


def _result(news, leads=None, warnings=None, slot="morning"):
    return {"generated_at": "2026-10-01T08:00:00+02:00", "slot": slot,
            "brief": {"news": news, "leads": leads or [], "warnings": warnings or []}}


class ComposeSlotTest(unittest.TestCase):
    SECTIONS = brief_lint.default_sections()
    BUDGET = dict(brief_lint.WORD_BUDGET)

    def _morning(self):
        return _result([
            _news("A drafter paper", "https://arxiv.org/abs/2610.00001",
                  "It reports 2.1x throughput above batch 8, so it does not help interactive serving.", category="research",
                  source_type="arxiv"),
            _news("vllm-project/vllm v0.11.0", "https://github.com/vllm-project/vllm/releases/tag/v0.11.0",
                  "The default scheduler moves to chunked prefill, which raises memory on short prompts.",
                  category="releases"),
            _news("Vendor price cut", "https://openai.com/news/x",
                  "Input price fell from $3.00 to $1.80 per 1M tokens, so long batches get cheaper.", category="ai"),
            _news("A huge story", "https://openai.com/news/y", "This breakthrough is huge, which means a lot.", category="ai"),
            _news("No consequence", "https://openai.com/news/z", "", category="ai"),
            _news("Local news", "https://www.vilaweb.cat/x", "A local item that affects the city.", category="local"),
        ], warnings=["source_unavailable:rss:Ars Technica · Tech:3_runs_failed"])

    def test_morning_lints_clean_and_follows_the_format(self) -> None:
        text, stats = compose_brief.compose_slot(self._morning(), "morning", sections=self.SECTIONS,
                                                 word_budget=self.BUDGET, tz="Europe/Madrid")
        lines = text.splitlines()
        self.assertEqual(lines[0], "Morning brief 2026-10-01  (Europe/Madrid)")
        self.assertEqual(lines[1], "")
        for header in ("Research worth your time", "Shipped", "Industry"):
            self.assertIn(header, lines)
            self.assertNotEqual(lines[lines.index(header) + 1], "", "no blank line after a header")
        self.assertLess(lines.index("Research worth your time"), lines.index("Shipped"))
        self.assertLess(lines.index("Shipped"), lines.index("Industry"))
        self.assertIn("  (arxiv.org/abs/2610.00001, as of 2026-10-01).", lines)
        gap = lines[-1]
        self.assertTrue(gap.startswith("Gap: ") and gap.endswith("."), gap)
        self.assertIn("not reached by the engine run", gap)
        self.assertIn("First thing today, Today, Needs a reply", gap)
        self.assertIn("unavailable 3 runs in a row: rss:Ars Technica · Tech", gap)
        self.assertNotIn("huge", text)
        self.assertNotIn("No consequence", text)
        self.assertEqual(stats["lint_dropped"], 1)
        self.assertEqual(stats["no_consequence"], 1)
        self.assertEqual(stats["unplaced"], 1)
        findings = brief_lint.lint_brief(brief_lint.Brief(text, "2026-10-01-morning.md"),
                                         {"sections": self.SECTIONS, "word_budget": self.BUDGET}, None)
        self.assertEqual([f.rule for f in findings if f.severity == "ERROR"], [])
        self.assertNotIn("STATE001", {f.rule for f in findings})
        self.assertNotIn("SEC002", {f.rule for f in findings})
        self.assertNotIn("SEC003", {f.rule for f in findings})

    def test_section_caps_and_the_word_budget_hold(self) -> None:
        many = [_news(f"Lab update number {i}", f"https://openai.com/news/{i}",
                      "The change lowers latency for every request, so your batch jobs finish sooner than before "
                      "and the queue clears faster on weekdays.", category="ai") for i in range(12)]
        many += [_news(f"Paper {i}", f"https://arxiv.org/abs/2610.{i:05d}",
                       "It needs half the memory of the baseline, so it fits on one 24 GB card " * 3,
                       category="research", source_type="arxiv") for i in range(8)]
        text, stats = compose_brief.compose_slot(_result(many), "morning", sections=self.SECTIONS,
                                                 word_budget={"morning": 120})
        self.assertLessEqual(brief_lint.Brief(text, "x-morning.md").body_words, 120)
        self.assertGreater(stats["budget_cut"], 0)
        self.assertGreater(stats["over_cap"], 0)
        sections = {t: items for _l, t, items in brief_lint.Brief(text, "x-morning.md").sections}
        self.assertLessEqual(len(sections.get("Industry", [])), 2)

    def test_afternoon_is_the_delta_section(self) -> None:
        text, _ = compose_brief.compose_slot(self._morning(), "afternoon", sections=self.SECTIONS,
                                             word_budget=self.BUDGET)
        lines = text.splitlines()
        self.assertEqual(lines[0], "Afternoon brief 2026-10-01")
        self.assertIn("What changed since this morning", lines)
        self.assertNotIn("Research worth your time", lines)
        sections = {t: items for _l, t, items in brief_lint.Brief(text, "x-afternoon.md").sections}
        self.assertLessEqual(len(sections["What changed since this morning"]), 3)

    def test_night_takes_no_external_items(self) -> None:
        text, stats = compose_brief.compose_slot(self._morning(), "night", sections=self.SECTIONS,
                                                 word_budget=self.BUDGET)
        self.assertEqual(stats["items"], 0)
        self.assertNotIn("arxiv.org", text)
        self.assertIn("What actually happened", text.splitlines()[-1])

    def test_model_line_without_a_marker_is_framed_not_invented(self) -> None:
        item = _news("Model card update", "https://huggingface.co/org/model",
                     "The context window is 128k tokens.", category="releases", why_source="model")
        rendered = compose_brief.render_item(item, "2026-10-01")
        self.assertIn("this matters because the context window is 128k tokens", rendered)
        self.assertTrue(compose_brief.has_consequence(rendered))

    def test_compose_file_writes_next_to_the_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "2026-10-01-morning.json"
            src.write_text(json.dumps(self._morning()), encoding="utf-8")
            out, stats = compose_brief.compose_file(src, tz="Europe/Madrid", state_root=str(Path(tmp) / "state"))
            self.assertEqual(out.name, "2026-10-01-morning.md")
            data = out.read_bytes()
            self.assertNotIn(b"\r\n", data)
            self.assertFalse(data.startswith(b"\xef\xbb\xbf"))
            self.assertEqual(stats["errors"], 0)
            self.assertEqual(stats["slot"], "morning")

    def test_slot_follows_the_name_then_the_hour(self) -> None:
        when = datetime(2026, 10, 1, 15, 0)
        self.assertEqual(compose_brief.slot_for("Night", when), "night")
        self.assertEqual(compose_brief.slot_for("Briefing", when), "afternoon")
        self.assertEqual(compose_brief.slot_for("", datetime(2026, 10, 1, 7, 0)), "morning")


# ------------------------------------------------------------------ health rule
class SourceHealthTest(unittest.TestCase):
    def test_three_failed_runs_in_a_row_warn_and_recovery_is_reported(self) -> None:
        doc = {"schema": 1, "sources": {}}
        outcome = {"rss:Ars Technica · Tech": "error:ConnectError", "arxiv": "ok"}
        self.assertEqual(source_health.apply_outcomes(doc, outcome), [])
        self.assertEqual(source_health.apply_outcomes(doc, outcome), [])
        warnings = source_health.apply_outcomes(doc, outcome)
        self.assertEqual(warnings, ["source_unavailable:rss:Ars Technica · Tech:3_runs_failed"])
        self.assertEqual(doc["sources"]["rss:Ars Technica · Tech"]["status"], "unavailable")
        self.assertEqual(source_health.unavailable_sources(warnings), ["rss:Ars Technica · Tech"])
        again = source_health.apply_outcomes(doc, outcome)
        self.assertEqual(again, ["source_unavailable:rss:Ars Technica · Tech:4_runs_failed"], "warns every run")
        self.assertEqual(source_health.apply_outcomes(doc, {"rss:Ars Technica · Tech": "ok"}),
                         ["source_recovered:rss:Ars Technica · Tech"])
        self.assertEqual(doc["sources"]["rss:Ars Technica · Tech"]["consecutive_failures"], 0)

    def test_a_success_in_between_resets_and_absence_is_not_failure(self) -> None:
        doc = {"schema": 1, "sources": {}}
        for outcome in ("error:x", "error:x", "ok", "error:x", "error:x"):
            self.assertEqual(source_health.apply_outcomes(doc, {"hackernews": outcome}), [])
        source_health.apply_outcomes(doc, {})  # not attempted this run
        self.assertEqual(doc["sources"]["hackernews"]["consecutive_failures"], 2)

    def test_state_file_round_trips_and_a_bad_file_starts_over(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "briefing" / "source-health.json"
            for _ in range(3):
                warnings = source_health.update_health(path, {"reddit": "error:HTTPStatusError"})
            self.assertEqual(warnings, ["source_unavailable:reddit:3_runs_failed"])
            self.assertNotIn(b"\r\n", path.read_bytes())
            path.write_text("{oops", encoding="utf-8")
            self.assertEqual(source_health.update_health(path, {"reddit": "error:x"}), [])


# ------------------------------------------------------------------ G10-G12 collectors
class CollectorParsersTest(unittest.TestCase):
    """Offline parsers. The live shapes are NOT verified: tests/test_live_fixtures.py does that on the Mac."""

    def test_daily_papers_accepts_nested_and_flat_and_drops_bad_ids(self) -> None:
        body = json.dumps([
            {"paper": {"id": "2610.01234", "title": "A <b>paper</b>", "summary": "It needs less memory.",
                       "upvotes": 41, "publishedAt": "2026-10-01T00:00:00Z"}},
            {"id": "2610.05678v2", "title": "Flat shape", "summary": ""},
            {"paper": {"id": "not-an-id", "title": "dropped"}},
            {"paper": {"id": "2610.01234", "title": "duplicate"}},
            "junk",
        ])
        items = parse_daily_papers(body)
        self.assertEqual([i.title for i in items], ["A paper", "Flat shape"])
        self.assertEqual(items[0].source_ref, "https://arxiv.org/abs/2610.01234")
        self.assertEqual(items[0].raw["upvotes"], 41)
        self.assertEqual(parse_daily_papers("not json"), [])
        self.assertEqual(parse_daily_papers(json.dumps({"unexpected": True})), [])

    def test_lab_news_keeps_same_host_matching_links_only(self) -> None:
        page = """
        <a href="/news/claude-new-model">Introducing a new Claude model for coding</a>
        <a href="https://www.anthropic.com/news/policy-update?ref=x">A policy update for API customers</a>
        <a href="/news/short">Short</a>
        <a href="https://evil.example/news/claude-new-model">Phishing copy of the post title</a>
        <a href="/careers/engineer">We are hiring engineers in Europe</a>
        <a href="/news/claude-new-model">Introducing a new Claude model for coding</a>
        """
        items = parse_news_index(page, base_url="https://www.anthropic.com/news",
                                 link_pattern=r"^/news/[a-z0-9-]+$", label="Anthropic · News")
        self.assertEqual([i.source_ref for i in items],
                         ["https://www.anthropic.com/news/claude-new-model",
                          "https://www.anthropic.com/news/policy-update?ref=x"])
        self.assertEqual(parse_news_index(page, base_url="https://www.anthropic.com/news",
                                          link_pattern="(", label="x"), [])

    def test_registry_collectors_parse_and_tag_lead_and_provenance(self) -> None:
        source = {"id": "glm-hf", "collector": "hf_org", "hf_author": "zai-org", "since_days": 30, "max_items": 5,
                  "url": "https://huggingface.co/api/models?author=zai-org", "category": "ai_labs", "name": "GLM"}
        body = json.dumps([{"id": "zai-org/GLM-5", "lastModified": NOW.isoformat(), "downloads": 10},
                           {"id": "zai-org/old", "lastModified": (NOW - timedelta(days=90)).isoformat()}]).encode()
        items = collectors.parse(source, body, now=NOW)
        self.assertEqual([i.title for i in items], ["zai-org/GLM-5"])
        self.assertEqual(items[0].raw["registry_id"], "glm-hf")
        self.assertIs(items[0].raw["lead"], False)
        self.assertEqual(items[0].raw["feed_url"], source["url"])
        with self.assertRaises(ValueError):
            collectors.parse({"id": "x", "collector": "nope"}, b"")

    @unittest.skipUnless(FEEDPARSER, "feedparser not installed on this host (needed by the briefing interpreter)")
    def test_rss_collector_marks_digests_as_leads(self) -> None:
        rss = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>
        <item><title>Week 40 digest</title><link>https://lastweekin.ai/p/40</link><description>d</description></item>
        </channel></rss>"""
        source = {"id": "last-week-in-ai", "collector": "rss", "lead": True, "url": "https://lastweekin.ai/feed",
                  "category": "newsletters", "name": "Last Week in AI"}
        items = collectors.parse(source, rss)
        self.assertTrue(items and all(is_lead(i) for i in items))

    def test_enabled_collector_without_a_fixture_is_not_fetched(self) -> None:
        from engine.brief import live

        registry = {"sources": [{"id": "hf-daily-papers-test", "collector": "hf_daily_papers", "status": "enabled",
                                 "url": "https://huggingface.co/api/daily_papers"}]}
        out = live.LiveBriefInputs()
        with mock.patch.object(collectors, "fetch_live", side_effect=AssertionError("network")):
            asyncio.run(live._collect_registry_sources(registry, out))
        self.assertEqual(out.warnings, ["collector_without_live_fixture:hf-daily-papers-test:not_fetched"])

    def test_no_collector_source_is_enabled_today(self) -> None:
        import yaml

        registry = yaml.safe_load((SKILL / "config" / "source-registry.yaml").read_text(encoding="utf-8"))
        self.assertEqual(collectors.enabled_collector_sources(registry), [])
        ids = {s["id"] for s in registry["sources"] if s.get("collector")}
        self.assertTrue({"anthropic-news", "deepseek-hf", "glm-hf", "kimi-hf", "hf-daily-papers",
                         "simon-willison", "interconnects", "ahead-of-ai", "last-week-in-ai"} <= ids)


class CaptureScriptTest(unittest.TestCase):
    def setUp(self) -> None:
        spec = importlib.util.spec_from_file_location("capture_live_fixture_r13", SCRIPTS / "capture_live_fixture.py")
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)

    def test_refuses_without_luis_and_for_unknown_sources(self) -> None:
        code, msg = self.mod.capture("hf-daily-papers", approved="", get=self._never)
        self.assertEqual(code, 2)
        self.assertIn("REFUSED", msg)
        code, _ = self.mod.capture("yt-worldofai", approved="yes", get=self._never)
        self.assertEqual(code, 2, "a source with no collector cannot be captured")

    def test_saves_fixture_and_meta_then_parses(self) -> None:
        body = json.dumps([{"paper": {"id": "2610.01234", "title": "A paper", "summary": "s"}}]).encode()
        with tempfile.TemporaryDirectory() as tmp:
            code, msg = self.mod.capture("hf-daily-papers", approved="yes, capture it (Luis)",
                                         fixture_root=Path(tmp), get=lambda url: (200, body))
            self.assertEqual(code, 0, msg)
            self.assertIn("PARSED 1 items", msg)
            self.assertEqual((Path(tmp) / "hf-daily-papers.json").read_bytes(), body)
            meta = json.loads((Path(tmp) / "hf-daily-papers.meta.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["approved"], "yes, capture it (Luis)")
            self.assertEqual(meta["url"], "https://huggingface.co/api/daily_papers")

    def test_unparseable_or_failed_capture_is_exit_1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code, msg = self.mod.capture("hf-daily-papers", approved="yes", fixture_root=Path(tmp),
                                         get=lambda url: (200, b'{"other": "shape"}'))
            self.assertEqual(code, 1)
            self.assertIn("do not enable", msg)
            code, msg = self.mod.capture("deepseek-hf", approved="yes", fixture_root=Path(tmp),
                                         get=lambda url: (503, b""))
            self.assertEqual(code, 1)
            self.assertFalse((Path(tmp) / "deepseek-hf.json").exists())

    @staticmethod
    def _never(url):
        raise AssertionError("no network in tests")


# ------------------------------------------------------------------ run_brief end to end
class RunBriefEndToEndTest(unittest.TestCase):
    """run_brief.main: health warnings, curation, JSON and markdown, all offline."""

    def _payload(self):
        return {
            "ok": True, "errors": [], "news_count": 2,
            "source_outcomes": {"rss:Broken feed": "error:ConnectError", "arxiv": "ok"},
            "brief": {"warnings": [], "leads": [], "news": [
                {"card_id": "1", "source_type": "arxiv", "source_ref": "https://arxiv.org/abs/2610.00001",
                 "title": "Speculative decoding drafter", "category": "research", "score": 1.0, "matched_topics": ["ai_ml"],
                 "summary": "A 1B drafter reports 2.1x throughput above batch 8, so it does not help interactive serving.",
                 "verification": "verified_primary_source"},
                {"card_id": "2", "source_type": "rss", "source_ref": "https://github.com/pytorch/pytorch/releases/tag/v2.9.1",
                 "title": "PyTorch 2.9.1", "category": "releases", "score": 0.9, "matched_topics": ["tools"],
                 "summary": "PyTorch 2.9.1 drops CUDA 11.8 wheels, so build images on 11.8 break.",
                 "verification": "verified_primary_source"},
            ]},
        }

    def test_radar_recommendations_follow_final_published_cards(self) -> None:
        import run_brief
        news = self._payload()["brief"]["news"]
        brief = {"planner_source": "offline-fake-orch",
                 "weather": {"one_liner": "Dry", "rain_windows": []},
                 "recommendations": [{"title": "Skim the top news card", "rationale": "Start with 1."}]}
        run_brief._reconcile_radar_recommendations(brief, news, news[1:])
        self.assertIn("2", brief["recommendations"][1]["rationale"])
        self.assertNotIn("1:", brief["recommendations"][1]["rationale"])
        run_brief._reconcile_radar_recommendations(brief, news, [])
        self.assertEqual([r["title"] for r in brief["recommendations"]], ["Use the weather window"])

    def test_radar_withholds_model_recommendations_when_cards_were_filtered(self) -> None:
        import run_brief
        news = self._payload()["brief"]["news"]
        brief = {"planner_source": "orch:local", "recommendations": [{"title": "Read a story", "rationale": "Read it."}]}
        run_brief._reconcile_radar_recommendations(brief, news, news)
        self.assertEqual(len(brief["recommendations"]), 1)
        run_brief._reconcile_radar_recommendations(brief, news, news[1:])
        self.assertEqual(brief["recommendations"], [])
        self.assertIn("planner_recommendations_withheld:news_filtered", brief["warnings"])

    def test_three_runs_write_json_markdown_and_flag_the_failing_source(self) -> None:
        import run_brief

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            patches = [
                mock.patch.object(run_brief, "BRIEFS_DIR", root / "data" / "briefs"),
                mock.patch.object(run_brief, "SOURCE_HEALTH_PATH", root / "data" / "briefing" / "source-health.json"),
                mock.patch.object(run_brief, "YOUTUBE_CHANNELS_PATH", root / "data" / "briefing" / "youtube-channels.json"),
                mock.patch.object(run_brief, "APP_ROOT", root),
                mock.patch.object(run_brief, "get_settings", return_value=_settings()),
                mock.patch.object(run_brief, "_publish_artifact"),
                mock.patch.object(compose_brief.brief_lint, "DEFAULT_STATE_ROOT", str(root / "state")),
                mock.patch("sys.stdout", new_callable=io.StringIO),
            ]
            for p in patches:
                p.start()
            try:
                for _ in range(3):
                    with mock.patch.object(run_brief, "run_brief_payload", return_value=self._payload()):
                        self.assertEqual(run_brief.main(["morning", "--no-curate"]), 0)
            finally:
                for p in reversed(patches):
                    p.stop()
            day = datetime.now().strftime("%Y-%m-%d")
            result = json.loads((root / "data" / "briefs" / f"{day}-morning.json").read_text(encoding="utf-8"))
            markdown = (root / "data" / "briefs" / f"{day}-morning.md").read_text(encoding="utf-8")
        brief = result["brief"]
        self.assertIn("source_unavailable:rss:Broken feed:3_runs_failed", brief["warnings"])
        self.assertEqual(brief["curation"]["model_state"], "disabled")
        self.assertIn("unavailable 3 runs in a row: rss:Broken feed", markdown)
        self.assertTrue(markdown.startswith("Morning brief "))
        self.assertIn("(Europe/Madrid)", markdown.splitlines()[0])
        findings = brief_lint.lint_brief(brief_lint.Brief(markdown, f"{day}-morning.md"), None, None)
        self.assertEqual([f.rule for f in findings if f.severity == "ERROR"], [])

    def test_radar_curator_uses_loopback_default_and_refuses_remote(self) -> None:
        import run_brief
        from types import SimpleNamespace
        local = SimpleNamespace(orch_base_url="http://127.0.0.1:8199/v1", orch_model="", model_api_key="secret")
        run_brief._configure_radar_curator(local)
        self.assertEqual(local.orch_model, "occamy-1.0-oq6e-mtp")
        self.assertEqual(local.model_api_key, "not-needed")
        remote = SimpleNamespace(orch_base_url="https://example.com/v1", orch_model="remote")
        with self.assertRaises(ValueError):
            run_brief._configure_radar_curator(remote)

    def test_unique_research_runs_preserve_each_report_and_skip_youtube(self) -> None:
        import run_brief
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(run_brief, "BRIEFS_DIR", root / "briefs"), \
                    mock.patch.object(run_brief, "SOURCE_HEALTH_PATH", root / "health.json"), \
                    mock.patch.object(run_brief, "APP_ROOT", root), \
                    mock.patch.object(run_brief, "get_settings", return_value=_settings()), \
                    mock.patch.object(run_brief, "_publish_artifact"), \
                    mock.patch.object(run_brief, "run_brief_payload", return_value=self._payload()) as collect, \
                    mock.patch.object(compose_brief.brief_lint, "DEFAULT_STATE_ROOT", str(root / "state")), \
                    mock.patch("sys.stdout", new_callable=io.StringIO):
                for _ in range(2):
                    self.assertEqual(run_brief.main(["Personal Crew Radar", "--no-curate", "--exclude-youtube", "--unique-run"]), 0)
                self.assertTrue(all(call.kwargs["include_youtube"] is False for call in collect.call_args_list))
            reports = list((root / "briefs").glob("*.json"))
            self.assertEqual(len(reports), 2)
            self.assertTrue(all(json.loads(path.read_text())["slot"] == "Personal Crew Radar" for path in reports))

    def test_repeated_research_removes_recommendation_for_deduplicated_card(self) -> None:
        import run_brief
        def payload():
            data = self._payload()
            data["brief"].update(planner_source="offline-fake-orch",
                weather={"one_liner": "Dry", "rain_windows": []},
                recommendations=[{"title": "Skim the top news card", "rationale": "Start with 1."}])
            return data
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(run_brief, "BRIEFS_DIR", root / "briefs"), \
                    mock.patch.object(run_brief, "SOURCE_HEALTH_PATH", root / "health.json"), \
                    mock.patch.object(run_brief, "APP_ROOT", root), \
                    mock.patch.object(run_brief, "get_settings", return_value=_settings()), \
                    mock.patch.object(run_brief, "_publish_artifact", return_value=True), \
                    mock.patch.object(run_brief, "run_brief_payload", side_effect=[payload(), payload()]), \
                    mock.patch("sys.stdout", new_callable=io.StringIO):
                args = ["Personal Crew Radar", "--no-curate", "--exclude-youtube", "--unique-run"]
                self.assertEqual(run_brief.main(args), 0)
                # This test is about the final output after filtering, independent of publication eligibility.
                with mock.patch.object(run_brief, "_research_complete", return_value=True):
                    self.assertEqual(run_brief.main(args), 0)
            reports = [json.loads(p.read_text()) for p in (root / "briefs").glob("*.json")]
            filtered = next(report for report in reports if not report["brief"]["news"])
            self.assertEqual([r["title"] for r in filtered["brief"]["recommendations"]], ["Use the weather window"])

    def test_failed_research_is_not_published_or_used_to_suppress_retry(self) -> None:
        import run_brief
        fake = FakeCurator({"Speculative decoding drafter": "It does not help interactive serving for you."})
        fake.close = lambda: None
        first = self._payload()
        first["errors"] = ["fixture source failed"]
        second = self._payload()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            briefs = root / "briefs"
            briefs.mkdir()
            existing = briefs / f"{datetime.now().strftime('%Y-%m-%d')}-night.md"
            existing.write_text("existing unrelated brief")
            with mock.patch.object(run_brief, "BRIEFS_DIR", briefs), \
                    mock.patch.object(run_brief, "SOURCE_HEALTH_PATH", root / "health.json"), \
                    mock.patch.object(run_brief, "APP_ROOT", root), \
                    mock.patch.object(run_brief, "get_settings", return_value=_settings()), \
                    mock.patch.object(run_brief, "_publish_artifact") as publish, \
                    mock.patch.object(run_brief, "_curator", return_value=(fake, "ready")), \
                    mock.patch.object(run_brief, "run_brief_payload", side_effect=[first, second]), \
                    mock.patch("sys.stdout", new_callable=io.StringIO), \
                    mock.patch("sys.stderr", new_callable=io.StringIO):
                args = ["Personal Crew Radar", "--exclude-youtube", "--unique-run"]
                self.assertEqual(run_brief.main(args), 0)
                publish.assert_not_called()
                self.assertEqual(run_brief.main(args), 0)
                publish.assert_called_once()
                self.assertFalse(publish.call_args.kwargs["no_curate"])
                self.assertTrue(publish.call_args.kwargs["exclude_youtube"])
                self.assertTrue(publish.call_args.kwargs["brief_file"].is_file())
            reports = sorted(briefs.glob("*-personal-crew-radar-*.json"))
            self.assertEqual(len(reports), 2)
            self.assertTrue(all(len(json.loads(p.read_text())["brief"]["news"]) == 2 for p in reports))
            for report in reports:
                markdown = report.with_suffix(".md").read_text()
                self.assertIn("Speculative decoding drafter", markdown)
                self.assertIn("https://arxiv.org/abs/2610.00001", markdown)
                self.assertIn("Model draft; verify source", markdown)
            self.assertEqual(existing.read_text(), "existing unrelated brief")

    def test_corrected_report_cannot_suppress_retry(self) -> None:
        import run_brief
        result = self._payload()
        result["brief"]["curation"] = {"model_state": "ready", "model": 1}
        for item in result["brief"]["news"]:
            item.update(why_source="model", why="A complete grounded sentence.")
        result["publication"] = {"status": "published"}
        self.assertTrue(run_brief._research_complete(result))
        result["brief"]["warnings"].append("manual_correction:unsupported_model_claim_removed")
        self.assertFalse(run_brief._research_complete(result))

    def test_radar_retries_failed_curator_and_keeps_model_provenance(self) -> None:
        import run_brief
        payload = self._payload()
        payload['brief']['news'] = [{
            'card_id': '1', 'title': 'Embassy damaged in attack',
            'source_ref': 'https://example.org/news', 'matched_topics': ['geopolitics'],
            'summary': 'Officials said the attack killed eight people and damaged the embassy.',
            'verification': 'verified_curated_feed'}]
        primary = mock.Mock()
        primary.source_excerpt.return_value = 'The attack killed 14 people.'
        fallback = mock.Mock()
        fallback.source_excerpt.return_value = 'Officials said the attack killed eight people and damaged the embassy.'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(run_brief, 'BRIEFS_DIR', root / 'briefs'), \
                 mock.patch.object(run_brief, 'SOURCE_HEALTH_PATH', root / 'health.json'), \
                 mock.patch.object(run_brief, 'APP_ROOT', root), \
                 mock.patch.object(run_brief, 'get_settings', return_value=_settings()), \
                 mock.patch.object(run_brief, '_configure_radar_curator'), \
                 mock.patch.object(run_brief, '_enrich_research_context'), \
                 mock.patch.object(run_brief, '_curator', return_value=(primary, 'ready')), \
                 mock.patch.object(run_brief, '_radar_fallback_curator', return_value=fallback), \
                 mock.patch.object(run_brief, '_publish_artifact', return_value=True) as publish, \
                 mock.patch.object(run_brief, 'run_brief_payload', return_value=payload), \
                 mock.patch('sys.stdout', new_callable=io.StringIO):
                self.assertEqual(run_brief.main(['Personal Crew Radar', '--local-curator', '--unique-run']), 0)
            path = next((root / 'briefs').glob('*.json'))
            result = json.loads(path.read_text())
            self.assertTrue(run_brief._research_complete(result))
            self.assertEqual(result['brief']['curation']['model'], 1)
            self.assertEqual(result['brief']['news'][0]['why_requested_model'], 'inkling-2-mini-oq4e-mtp')
            self.assertIn('local_inkling_fallback:source_excerpt_verify_source', result['brief']['warnings'])
            self.assertIn('Source excerpt selected with Inkling; verify source', path.with_suffix('.md').read_text())
            publish.assert_called_once()
            primary.close.assert_called_once()
            fallback.close.assert_called_once()

    def test_radar_retains_and_retries_items_without_grounded_explanations(self) -> None:
        import run_brief
        from engine.brief.history import compare_with_history
        payload = self._payload()
        pending = {"title": "Unspecified model", "source_ref": "https://example.org/model",
                   "summary": "updated: 2026-11-30", "matched_topics": ["ai_ml"]}
        uncurated = {"title": "Collection index", "source_ref": "https://example.org/index",
                     "summary": "The collection contains recorded presentations, workshop notes, archived photographs and session descriptions.",
                     "matched_topics": ["ai_ml"]}
        self.assertTrue(compose_brief.sufficient_source_summary(uncurated["summary"]))
        self.assertIsNone(compose_brief.pick_consequence(uncurated["summary"], uncurated["title"]))
        payload["brief"]["news"].extend([pending, uncurated])
        fake = FakeCurator({"Speculative decoding drafter": "It does not help interactive serving for you."})
        fake.close = lambda: None
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(run_brief, "BRIEFS_DIR", root / "briefs"), \
                 mock.patch.object(run_brief, "SOURCE_HEALTH_PATH", root / "health.json"), \
                 mock.patch.object(run_brief, "APP_ROOT", root), \
                 mock.patch.object(run_brief, "get_settings", return_value=_settings()), \
                 mock.patch.object(run_brief, "_publish_artifact", return_value=True), \
                 mock.patch.object(run_brief, "_curator", return_value=(fake, "ready")), \
                 mock.patch.object(run_brief, "run_brief_payload", return_value=payload), \
                 mock.patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(run_brief.main(["Personal Crew Radar", "--unique-run", "--exclude-youtube"]), 0)
            path = next((root / "briefs").glob("*.json"))
            result = json.loads(path.read_text())
            waiting = result["brief"]["pending_source_review"]
            self.assertEqual([item["title"] for item in waiting], [pending["title"], uncurated["title"]])
            self.assertNotIn(uncurated["title"], [item["title"] for item in result["brief"]["news"]])
            self.assertTrue(run_brief._research_complete(result))
            self.assertIn("Needs source review", path.with_suffix(".md").read_text())
            visible, _ = compare_with_history([pending, uncurated], [(datetime.now(timezone.utc), path, result)])
            self.assertEqual(len(visible), 2)

    def test_radar_separates_unmatched_discoveries_without_losing_them(self) -> None:
        import run_brief
        payload = self._payload()
        payload["brief"]["news"].append({"title": "Interesting but unmatched discovery", "source_ref": "https://example.org/unmatched", "summary": "A source with no configured interest keywords.", "matched_topics": []})
        fake = FakeCurator({"Speculative decoding drafter": "It does not help interactive serving for you."})
        fake.close = lambda: None
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(run_brief, "BRIEFS_DIR", root / "briefs"), \
                    mock.patch.object(run_brief, "SOURCE_HEALTH_PATH", root / "health.json"), \
                    mock.patch.object(run_brief, "APP_ROOT", root), \
                    mock.patch.object(run_brief, "get_settings", return_value=_settings()), \
                    mock.patch.object(run_brief, "_publish_artifact", return_value=True), \
                    mock.patch.object(run_brief, "_curator", return_value=(fake, "ready")), \
                    mock.patch.object(run_brief, "run_brief_payload", return_value=payload), \
                    mock.patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(run_brief.main(["Personal Crew Radar", "--exclude-youtube", "--unique-run"]), 0)
            path = next((root / "briefs").glob("*.json"))
            result = json.loads(path.read_text())
            self.assertEqual(len(result["brief"]["news"]), 2)
            self.assertEqual(len(result["brief"]["other_news"]), 1)
            text = path.with_suffix(".md").read_text()
            self.assertIn("Matched interests: ai_ml", text)
            self.assertIn("# Other discoveries", text)
            self.assertIn("https://example.org/unmatched", text)

    def test_previously_unmatched_story_can_be_promoted_after_interest_changes(self) -> None:
        from engine.brief.history import compare_with_history
        old = {"source_ref": "https://example.org/item", "title": "Story", "summary": "Same", "matched_topics": []}
        new = {**old, "matched_topics": ["ai_ml"]}
        history = [(datetime.now(timezone.utc), Path("old.json"), {"slot": "Personal Crew Radar", "brief": {"news": [], "other_news": [old]}})]
        selected, _ = compare_with_history([new], history)
        self.assertEqual(selected[0]["change_status"], "updated")

    def test_publication_requires_matching_current_and_versioned_run(self) -> None:
        import subprocess
        import run_brief
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "artifact"
            (artifact / "versions").mkdir(parents=True)
            report = Path(tmp) / "report.json"
            run_id = "a" * 32
            report.write_text(json.dumps({"slot": "Personal Crew Radar", "run_id": run_id}))
            (artifact / "meta.json").write_text(json.dumps({"version": 1}))
            content = f"<!-- personal-crew-research-run:{run_id} -->\n<html></html>"
            current = artifact / "current.html"
            version = artifact / "versions/v1.html"
            current.write_text(content)
            version.write_text(content)
            with mock.patch.object(run_brief, "ARTIFACT_DIR", artifact), \
                    mock.patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, "", "")):
                self.assertTrue(run_brief._publish_artifact(brief_file=report))
                version.write_text("stale")
                self.assertFalse(run_brief._publish_artifact(brief_file=report))
                version.write_text(content)
                current.write_text(content.replace(run_id, "b" * 32))
                self.assertFalse(run_brief._publish_artifact(brief_file=report))
            with mock.patch.object(run_brief, "ARTIFACT_DIR", artifact), \
                    mock.patch("subprocess.run", return_value=subprocess.CompletedProcess([], 3, "", "failure")):
                self.assertFalse(run_brief._publish_artifact(brief_file=report))

    def test_the_curator_runs_inside_run_brief(self) -> None:
        import run_brief

        fake = FakeCurator({"Speculative decoding drafter": "It does not help interactive serving for you."})
        fake.close = lambda: None
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(run_brief, "BRIEFS_DIR", root / "briefs"), \
                    mock.patch.object(run_brief, "SOURCE_HEALTH_PATH", root / "health.json"), \
                    mock.patch.object(run_brief, "YOUTUBE_CHANNELS_PATH", root / "yt.json"), \
                    mock.patch.object(run_brief, "APP_ROOT", root), \
                    mock.patch.object(run_brief, "get_settings", return_value=_settings()), \
                    mock.patch.object(run_brief, "_publish_artifact"), \
                    mock.patch.object(run_brief, "_curator", return_value=(fake, "ready")), \
                    mock.patch.object(run_brief, "run_brief_payload", return_value=self._payload()), \
                    mock.patch.object(compose_brief.brief_lint, "DEFAULT_STATE_ROOT", str(root / "state")), \
                    mock.patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(run_brief.main(["morning"]), 0)
            day = datetime.now().strftime("%Y-%m-%d")
            result = json.loads((root / "briefs" / f"{day}-morning.json").read_text(encoding="utf-8"))
        news = result["brief"]["news"]
        self.assertEqual([n["why_source"] for n in news], ["model", "summary"])
        self.assertEqual(result["brief"]["curation"], {"model_state": "ready", "model": 1, "summary": 1, "none": 0})


if __name__ == "__main__":
    unittest.main()
