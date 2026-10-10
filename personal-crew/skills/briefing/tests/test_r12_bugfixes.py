"""Offline regression tests for the bugs fixed in round 12 (R12-B).

One test (or a small group) per bug, named after what was broken. No network:
every HTTP-shaped object is built in memory, and the YouTube fetch is replaced
with a stub.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
import tempfile
import unittest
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

import httpx  # noqa: E402

from engine.brief.embedder import DeterministicEmbedder  # noqa: E402
from engine.brief.engine import HeuristicQuarClient  # noqa: E402
from engine.brief.fetchers.base import FetchedItem  # noqa: E402
from engine.brief.fetchers.youtube import attach_transcript, pick_caption_file  # noqa: E402
from engine.brief.interests import topic_keywords, transcript_langs  # noqa: E402
from engine.brief.pipeline import run_brief_pipeline  # noqa: E402
from engine.brief.ranker import RankedItem, _canonical_key  # noqa: E402
from engine.brief.verification import _page_text  # noqa: E402
from engine.brief.weather import WeatherReport  # noqa: E402

FEEDPARSER = importlib.util.find_spec("feedparser") is not None


class RankerTitleKeyTest(unittest.TestCase):
    """Bug: r"\\W+" in a raw string matched a literal backslash, so titles were never normalised."""

    def test_punctuation_and_case_do_not_split_one_story(self) -> None:
        a = RankedItem(card_id="1", source_type="rss", source_ref=None, title="Hello, World!", summary="", score=0)
        b = RankedItem(card_id="2", source_type="rss", source_ref=None, title="hello world", summary="", score=0)
        self.assertEqual(_canonical_key(a), _canonical_key(b))
        self.assertEqual(_canonical_key(a), "title:hello world")


class VerificationScriptStripTest(unittest.TestCase):
    """Bug: the <script>/<style> stripper used \\b and \\1 inside a raw string and never matched."""

    def test_script_and_style_text_is_not_page_text(self) -> None:
        body = (b"<html><head><style>.x{color:red}</style><script>var leaked = 'secret token';</script>"
                b"</head><body><h1>Real headline</h1></body></html>")
        response = httpx.Response(200, content=body, headers={"content-type": "text/html"})
        text = _page_text(response)
        self.assertIn("Real headline", text)
        self.assertNotIn("leaked", text)
        self.assertNotIn("color:red", text)


class PipelineWeatherImportTest(unittest.TestCase):
    """Bug: pipeline.py used WeatherReport, NamedWeatherReport and fetch_weather_from_json without importing them."""

    def _run(self, **kwargs):
        return run_brief_pipeline(quar_client=HeuristicQuarClient(), embed_client=DeterministicEmbedder(),
                                  fetched_items=[], **kwargs)

    def test_single_report_without_comparison_does_not_raise(self) -> None:
        report = WeatherReport(location="Barcelona", current_temp_c=21.0, current_weather="Clear sky",
                               high_c=24.0, low_c=17.0)
        out = self._run(weather_report=report)
        self.assertIs(out.weather, report)
        self.assertEqual([named.city for named in out.weather_comparison], ["Barcelona"])
        self.assertFalse([e for e in out.errors if "NameError" in e], out.errors)

    def test_weather_fixture_parses_instead_of_name_error(self) -> None:
        fixture = json.dumps({
            "current": {"time": "2026-10-01T10:00", "temperature_2m": 20.0, "precipitation": 0.0,
                        "weather_code": 0, "wind_speed_10m": 5.0},
            "hourly": {"time": ["2026-10-01T10:00", "2026-10-01T11:00"],
                       "temperature_2m": [20.0, 22.0], "precipitation": [0.0, 0.0],
                       "weather_code": [0, 0], "wind_speed_10m": [5.0, 6.0]},
        })
        out = self._run(weather_fixture=fixture)
        self.assertFalse([e for e in out.errors if "weather parse failed" in e], out.errors)
        self.assertIsNotNone(out.weather)


class BriefStateRootTest(unittest.TestCase):
    """Bug: --root defaulted to the cwd-relative "state", so a run from the app root wrote an un-ignored personal-crew/state/."""

    def test_default_root_is_the_skill_state_folder_from_any_cwd(self) -> None:
        import brief

        with tempfile.TemporaryDirectory() as tmp, mock.patch("os.getcwd", return_value=tmp):
            args = brief.build_parser().parse_args(["validate"])
        self.assertEqual(Path(args.root), SKILL / "state")
        self.assertTrue(Path(args.root).is_absolute())


class PublishGuardTest(unittest.TestCase):
    """Bug: the renderer published into ~/.kiro/crew/artifacts/daily-brief, which on this host is the WORK Daily brief."""

    def _artifact(self, root: Path, tags: list[str], kind: str = "markdown") -> Path:
        root.mkdir(parents=True)
        (root / "meta.json").write_text(json.dumps({"version": 4, "kind": kind, "tags": tags}), encoding="utf-8")
        (root / "current.html").write_text("ORIGINAL", encoding="utf-8")
        return root

    def test_refuses_an_artifact_without_the_news_brief_tag(self) -> None:
        import render_brief_artifact as r

        with tempfile.TemporaryDirectory() as tmp:
            target = self._artifact(Path(tmp) / "daily-brief", ["brief", "rolling", "daily"])
            with self.assertRaises(r.PublishRefused):
                r._publish("<html>news</html>", artifact_dir=target)
            self.assertEqual((target / "current.html").read_text(encoding="utf-8"), "ORIGINAL")
            self.assertEqual(json.loads((target / "meta.json").read_text(encoding="utf-8"))["version"], 4)
            self.assertFalse(list(target.glob("meta.json.bak-*")))

    def test_publishes_into_its_own_tagged_artifact(self) -> None:
        import render_brief_artifact as r

        with tempfile.TemporaryDirectory() as tmp:
            target = self._artifact(Path(tmp) / "news-brief", ["news-brief"], kind="widget")
            out = r._publish("<html>news</html>", artifact_dir=target)
            self.assertTrue(out.is_file())
            self.assertEqual((target / "current.html").read_text(encoding="utf-8"), "<html>news</html>")
            self.assertEqual(json.loads((target / "meta.json").read_text(encoding="utf-8"))["version"], 5)

    def test_default_targets_are_the_news_brief_artifact(self) -> None:
        import render_brief_artifact as r

        self.assertEqual(r.DEFAULT_ARTIFACT_DIR.name, "news-brief")
        text = (SCRIPTS / "run_brief.py").read_text(encoding="utf-8")
        self.assertNotIn('"daily-brief"', text)
        self.assertIn('"news-brief"', text)


class RendererTranscriptLimitTest(unittest.TestCase):
    """Bug: the renderer's transcript limit was global, so only the first channel got transcripts."""

    def test_limit_applies_per_channel(self) -> None:
        import render_brief_artifact as r

        def video(channel: str, n: int) -> FetchedItem:
            return FetchedItem(source_type="youtube", source_ref=f"https://www.youtube.com/watch?v={channel}{n}",
                               title=f"{channel} video {n}", raw={"channel_id": channel, "video_id": f"{channel}{n}"})

        items = [video("A", 1), video("A", 2), video("B", 1), video("B", 2)]
        asked: list[str] = []

        async def fake_fetch(*_args, **_kwargs):
            return items

        def fake_transcript(video_id, langs=("en",)):
            asked.append(video_id)
            return None

        with mock.patch.object(r, "fetch_youtube_live", fake_fetch), \
                mock.patch.object(r, "fetch_transcript", fake_transcript):
            asyncio.run(r._youtube_rows(["A", "B"], 5, None, 1, True))
        self.assertEqual(asked, ["A1", "B1"])


class YouTubeTranscriptTests(unittest.TestCase):
    """Gap: transcripts were English-only, and takeaways ignored the interests.yaml keywords."""

    def test_configured_languages_are_read(self) -> None:
        self.assertEqual(transcript_langs({"feeds": {"youtube": {"transcript_langs": ["es", "en"]}}}), ("es", "en"))
        self.assertEqual(transcript_langs({}), ("en",))
        self.assertEqual(transcript_langs({"feeds": {"youtube": {"transcript_langs": ["; rm -rf", ""]}}}), ("en",))

    def test_caption_file_follows_the_language_order(self) -> None:
        paths = [Path("vid.en.vtt"), Path("vid.es.vtt")]
        self.assertEqual(pick_caption_file(paths, ("es", "en")).name, "vid.es.vtt")
        self.assertEqual(pick_caption_file([Path("vid.en-US.vtt"), Path("vid.fr.vtt")], ("en",)).name, "vid.en-US.vtt")

    def test_interest_keywords_lift_a_matching_sentence(self) -> None:
        transcript = (
            "The weather in the studio was nice today and everyone had coffee before we started. "
            "Our sponsor today is a password manager, check out the link in the description. "
            "The new robotics policy learned bimanual folding from forty demonstrations on real hardware."
        )
        item = FetchedItem(source_type="youtube", source_ref="https://www.youtube.com/watch?v=x", title="t", text="t")
        attach_transcript(item, transcript, keywords=["robotics"], limit=1)
        self.assertIn("robotics", item.raw["highlights"][0])
        self.assertIn("Transcript highlights:", item.text)

    def test_topic_keywords_come_from_every_topic(self) -> None:
        raw = {"topics": [{"name": "a", "keywords": ["LLM", "llm", "robotics"]}, {"name": "b", "keywords": ["CVE"]}]}
        self.assertEqual(topic_keywords(raw), ["LLM", "robotics", "CVE"])


class MissingYtDlpWarningTest(unittest.TestCase):
    """Gap: with transcripts on and no yt-dlp, every video silently had no takeaways."""

    def test_collector_warns_instead_of_silently_skipping(self) -> None:
        from engine.brief import live

        config = {"feeds": {"rss": [], "hackernews": {"enabled": False}, "arxiv": {"enabled": False},
                            "github_trending": {"enabled": False},
                            "youtube": {"enabled": True, "transcripts": True}}}

        async def no_weather(*_args, **_kwargs):
            raise OSError("offline test")

        settings = mock.Mock(default_lat=41.39, default_lon=2.17)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "interests.yaml"
            path.write_text(json.dumps(config), encoding="utf-8")  # JSON is valid YAML
            channels = Path(tmp) / "youtube-channels.json"
            channels.write_text(json.dumps({"schema": 1, "channels": []}), encoding="utf-8")
            with mock.patch.object(live, "transcripts_available", return_value=False), \
                    mock.patch.object(live, "fetch_weather_live", no_weather):
                out = asyncio.run(live.collect_live_brief_inputs(
                    settings=settings, interests_path=path, youtube_channels_path=channels))
        self.assertIn("youtube_transcripts_unavailable:yt-dlp_not_on_path", out.warnings)
        self.assertEqual(out.items, [])


class ChannelScanDefaultsTest(unittest.TestCase):
    """Gap: `youtube_scan.py scan` needed the channel typed out; it now defaults to the configured list.

    Since round 13 the list is the user's channel file; with none on disk it is
    the registry defaults (an id when the registry knows it, else the handle).
    """

    def test_scan_without_targets_uses_the_channel_list(self) -> None:
        import youtube_scan

        seen: dict = {}

        async def fake_scan(targets, **kwargs):
            seen["targets"] = targets
            seen["langs"] = kwargs.get("langs")
            return {"resolved": {}, "fetched": 0, "new": 0, "first_run": True, "state_path": None, "items": []}

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(youtube_scan, "CHANNELS_PATH", Path(tmp) / "absent.json"), \
                mock.patch.object(youtube_scan, "_scan", fake_scan), mock.patch("sys.stdout"):
            code = youtube_scan.main(["scan"])
            self.assertFalse((Path(tmp) / "absent.json").exists(), "a scan must never seed the user's file")
        self.assertEqual(code, 0)
        self.assertIn("UC2WmuBuFq6gL08QYG-JjXKw", seen["targets"])  # @intheworldofai, id known
        self.assertIn("@aiexplained-official", seen["targets"])      # R12-B-D2
        self.assertIn("@TwoMinutePapers", seen["targets"])           # R12-B-D2
        self.assertNotIn("@YannicKilcher", seen["targets"])          # still a candidate
        self.assertIn("en", seen["langs"])


class RssLazyImportTest(unittest.TestCase):
    """Bug: rss.py imported feedparser at module load, so the renderer and its tests died where it is absent."""

    def test_renderer_imports_without_feedparser(self) -> None:
        import render_brief_artifact  # noqa: F401  (import is the assertion)

    @unittest.skipIf(FEEDPARSER, "feedparser is installed here; the missing-module path cannot be exercised")
    def test_missing_feedparser_is_a_stated_error(self) -> None:
        from engine.brief.fetchers.rss import fetch_rss_from_xml

        with self.assertRaisesRegex(RuntimeError, "feedparser is not installed"):
            fetch_rss_from_xml("<rss/>")


class ArxivCandidatesEncodingTest(unittest.TestCase):
    """Bug: arxiv_triage wrote JSON with ensure_ascii=False in the platform encoding (cp1252 on Windows)."""

    def test_non_ascii_abstract_round_trips_as_utf8(self) -> None:
        spec = importlib.util.spec_from_file_location("arxiv_triage_r12", SCRIPTS / "arxiv_triage.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "c.json"
            module.write_candidates(out, {"candidates": [{"abstract": "Ω-scaling → 3× faster, naïve λ"}]})
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["candidates"][0]["abstract"],
                             "Ω-scaling → 3× faster, naïve λ")


class NoLegacyAgentsRootNamesTest(unittest.TestCase):
    """Inconsistency: scripts still called the app root AGENTS_ROOT after the agents repo was retired."""

    def test_scripts_use_app_root_names(self) -> None:
        offenders = []
        for path in SCRIPTS.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            if "AGENTS_ROOT" in text or "_agents_root" in text or "AGENTS_REPO_ROOT" in text.replace(
                    "`AGENTS_REPO_ROOT` is no longer", ""):
                offenders.append(path.name)
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
