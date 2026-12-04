"""0.3.1: a brief row shows the story's real age, not just "new this run".

Each source kind's publish date is read into the item, carried through the
pipeline payload as an aware-UTC ISO string (or null), and shown as an age chip.
"new this run" stays only when the source gave no usable date. Offline: every
feed is a fixture string, no fetch, no model.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
import tempfile
import time
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import mock

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

from app_paths import use_agent_core  # noqa: E402

try:
    use_agent_core()
except RuntimeError as exc:  # the pipeline needs the app's lib/
    raise unittest.SkipTest(str(exc))

import render_brief_artifact as render  # noqa: E402

from engine.brief import history  # noqa: E402
from engine.brief.embedder import DeterministicEmbedder  # noqa: E402
from engine.brief.engine import HeuristicQuarClient  # noqa: E402
from engine.brief.fetchers import arxiv, rss, youtube  # noqa: E402
from engine.brief.fetchers.base import FetchedItem  # noqa: E402
from engine.brief.pipeline import run_brief_pipeline  # noqa: E402

try:
    from engine.brief import published as pub  # noqa: E402
except ImportError:  # red before 0.3.1: the shared parser does not exist yet
    pub = None

FEEDPARSER = importlib.util.find_spec("feedparser") is not None
NOW = datetime(2026, 10, 4, 12, 0, tzinfo=UTC)


def _struct(text: str) -> time.struct_time:
    """What feedparser puts in *_parsed: a UTC struct_time."""
    return time.strptime(text, "%Y-%m-%dT%H:%M:%S")


class SharedParserTest(unittest.TestCase):
    """engine/brief/published.py: one parser, aware UTC out, None for anything unusable."""

    def setUp(self) -> None:
        self.assertIsNotNone(pub, "engine.brief.published is missing")

    def test_iso_z_and_offsets_become_utc(self) -> None:
        self.assertEqual(pub.parse_published("2026-10-04T08:00:00Z"), datetime(2026, 10, 4, 8, tzinfo=UTC))
        self.assertEqual(pub.published_iso("2026-10-03T15:30:00+02:00"), "2026-10-03T13:30:00+00:00")

    def test_rfc2822_and_struct_time_and_epoch(self) -> None:
        self.assertEqual(pub.published_iso("Sat, 03 Oct 2026 22:00:00 -0200"), "2026-10-04T00:00:00+00:00")
        self.assertEqual(pub.published_iso(_struct("2026-10-03T10:00:00")), "2026-10-03T10:00:00+00:00")
        self.assertEqual(pub.published_iso(1791100800), "2026-10-04T08:00:00+00:00")

    def test_naive_is_read_as_utc(self) -> None:
        self.assertEqual(pub.published_iso("2026-10-03T10:00:00"), "2026-10-03T10:00:00+00:00")

    def test_garbage_and_missing_are_none(self) -> None:
        for value in (None, "", "   ", "not a date", "yesterday", "2026-13-45", object(), True, float("nan")):
            with self.subTest(value=value):
                self.assertIsNone(pub.parse_published(value))
                self.assertIsNone(pub.published_iso(value))


class RssAtomEntryTest(unittest.TestCase):
    """rss._published_at reads feedparser's fields: RSS pubDate / dc:date, Atom published, else updated."""

    def test_rss_pubdate(self) -> None:
        entry = {"published": "Sat, 03 Oct 2026 10:00:00 GMT", "published_parsed": _struct("2026-10-03T10:00:00")}
        self.assertEqual(rss._published_at(entry), "2026-10-03T10:00:00+00:00")

    def test_rss_dc_date(self) -> None:
        # feedparser files <dc:date> under updated / updated_parsed
        entry = {"updated": "2026-10-03T11:00:00+01:00", "updated_parsed": _struct("2026-10-03T10:00:00")}
        self.assertEqual(rss._published_at(entry), "2026-10-03T10:00:00+00:00")

    def test_atom_published_wins_over_updated(self) -> None:
        entry = {"published": "2026-10-01T09:00:00Z", "published_parsed": _struct("2026-10-01T09:00:00"),
                 "updated": "2026-10-03T09:00:00Z", "updated_parsed": _struct("2026-10-03T09:00:00")}
        self.assertEqual(rss._published_at(entry), "2026-10-01T09:00:00+00:00")

    def test_atom_only_updated(self) -> None:
        entry = {"updated": "2026-10-03T09:00:00Z", "updated_parsed": _struct("2026-10-03T09:00:00")}
        self.assertEqual(rss._published_at(entry), "2026-10-03T09:00:00+00:00")

    def test_unparsed_but_readable_string_is_parsed(self) -> None:
        self.assertEqual(rss._published_at({"published": "2026-10-03T12:00:00+02:00"}), "2026-10-03T10:00:00+00:00")

    def test_garbage_or_missing_date_is_none_not_the_raw_text(self) -> None:
        self.assertIsNone(rss._published_at({"published": "sometime last week", "published_parsed": None}))
        self.assertIsNone(rss._published_at({}))


@unittest.skipUnless(FEEDPARSER, "feedparser is not installed")
class RssAtomXmlTest(unittest.TestCase):
    """The same four fixtures through fetch_rss_from_xml (needs feedparser)."""

    def _one(self, xml: str) -> object:
        return (rss.fetch_rss_from_xml(xml)[0].raw or {}).get("published_at")

    def test_rss_pubdate_xml(self) -> None:
        xml = ('<rss version="2.0"><channel><title>t</title><item><title>A</title><link>https://example.org/a</link>'
               '<pubDate>Sat, 03 Oct 2026 10:00:00 GMT</pubDate></item></channel></rss>')
        self.assertEqual(self._one(xml), "2026-10-03T10:00:00+00:00")

    def test_rss_dc_date_xml(self) -> None:
        xml = ('<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/"><channel><title>t</title><item>'
               '<title>A</title><link>https://example.org/a</link><dc:date>2026-10-03T11:00:00+01:00</dc:date>'
               '</item></channel></rss>')
        self.assertEqual(self._one(xml), "2026-10-03T10:00:00+00:00")

    def test_atom_published_xml(self) -> None:
        xml = ('<feed xmlns="http://www.w3.org/2005/Atom"><title>t</title><entry><title>A</title>'
               '<link href="https://example.org/a"/><published>2026-10-01T09:00:00Z</published>'
               '<updated>2026-10-03T09:00:00Z</updated></entry></feed>')
        self.assertEqual(self._one(xml), "2026-10-01T09:00:00+00:00")

    def test_atom_only_updated_xml(self) -> None:
        xml = ('<feed xmlns="http://www.w3.org/2005/Atom"><title>t</title><entry><title>A</title>'
               '<link href="https://example.org/a"/><updated>2026-10-03T09:00:00Z</updated></entry></feed>')
        self.assertEqual(self._one(xml), "2026-10-03T09:00:00+00:00")


YT_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"
      xmlns:media="http://search.yahoo.com/mrss/">
  <yt:channelId>UCabcdefghijklmnopqrstuv</yt:channelId>
  <title>Fixture Channel</title>
  <entry>
    <yt:videoId>vid1</yt:videoId><title>Dated video</title>
    <link rel="alternate" href="https://www.youtube.com/watch?v=vid1"/>
    <published>2026-10-03T15:30:00+02:00</published>
    <media:group><media:description>d</media:description></media:group>
  </entry>
  <entry>
    <yt:videoId>vid2</yt:videoId><title>Undated video</title>
    <link rel="alternate" href="https://www.youtube.com/watch?v=vid2"/>
    <published>not-a-date</published>
  </entry>
</feed>
"""

ARXIV_API_XML = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry><title>Dated paper</title><summary>s</summary><id>http://arxiv.org/abs/2610.00001v1</id>
    <link href="http://arxiv.org/abs/2610.00001v1"/><published>2026-10-01T17:59:59Z</published></entry>
  <entry><title>Garbage date paper</title><summary>s</summary><id>http://arxiv.org/abs/2610.00002v1</id>
    <link href="http://arxiv.org/abs/2610.00002v1"/><published>soon</published></entry>
</feed>
"""

ARXIV_RSS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>cs.AI</title>
  <item><title>Paper (arXiv:2610.00003v1 [cs.AI])</title><link>https://arxiv.org/abs/2610.00003</link>
    <description>arXiv:2610.00003v1 Announce Type: new Abstract: a.</description><pubDate>whenever</pubDate></item>
</channel></rss>
"""


class YouTubeAndArxivTest(unittest.TestCase):
    def test_youtube_published_at_is_utc(self) -> None:
        row = {"kind": "video", "title": "Visible video",
               "url": "https://www.youtube.com/watch?v=abcdefghijk"}
        item = youtube._visible_video(row, "UC" + "A" * 22, "2026-10-03T13:30:00+00:00")
        self.assertIsNotNone(item)
        self.assertIsNone(item.raw["published_at"])
        self.assertEqual(item.raw["via"], "ego_lite_laya_visible_page")

    def test_arxiv_api_published(self) -> None:
        dated, garbage = arxiv.fetch_arxiv_from_xml(ARXIV_API_XML)
        self.assertEqual(dated.raw["published_at"], "2026-10-01T17:59:59+00:00")
        self.assertIsNone(garbage.raw["published_at"])

    def test_arxiv_rss_garbage_pubdate_is_none(self) -> None:
        (item,) = arxiv._parse_arxiv_rss(ARXIV_RSS_XML)
        self.assertIsNone(item.raw["published_at"])


def _item(url: str, title: str, published: object) -> FetchedItem:
    return FetchedItem(source_type="rss", source_ref=url, title=title,
                       text=f"{title}\n\nA body about {title} with enough distinct words to digest well.",
                       links=[(title, url)], raw={"published_at": published})


class PipelinePayloadTest(unittest.TestCase):
    """The ranked news payload carries published_at (UTC ISO or null)."""

    def test_payload_carries_the_date_or_null(self) -> None:
        fresh = datetime.now(UTC) - timedelta(hours=3)
        items = [
            _item("https://example.org/dated", "Kernel scheduler patch lands upstream", fresh.isoformat()),
            _item("https://example.net/undated", "Volcano observatory raises alert level", None),
            _item("https://example.com/garbage", "Library opens a new reading room", "last tuesday"),
        ]
        out = run_brief_pipeline(quar_client=HeuristicQuarClient(), embed_client=DeterministicEmbedder(),
                                 fetched_items=items)
        news = {n["source_ref"]: n for n in json.loads(out.to_json())["news"]}
        self.assertEqual(set(news), {i.source_ref for i in items})
        self.assertEqual(news["https://example.org/dated"]["published_at"], fresh.isoformat())
        self.assertIsNone(news["https://example.net/undated"]["published_at"])
        self.assertIsNone(news["https://example.com/garbage"]["published_at"])

    def test_verified_story_takes_the_chosen_source_date(self) -> None:
        # the verified path swaps source_ref for the chosen corroborating item; the date follows the final ref
        from engine.brief.pipeline import _with_published
        from engine.brief.ranker import RankedItem

        chosen = _item("https://primary.example.org/post", "Primary post", "Sat, 03 Oct 2026 22:00:00 -0200")
        ranked = [RankedItem(card_id="c1", source_type="rss", source_ref=chosen.source_ref, title="t",
                             summary="s", score=1.0),
                  RankedItem(card_id="c2", source_type="rss", source_ref="https://unknown.example/x", title="u",
                             summary="s", score=0.5)]
        out = _with_published(ranked, [chosen])
        self.assertEqual(out[0].published_at, "2026-10-04T00:00:00+00:00")
        self.assertIsNone(out[1].published_at)


class StoredStateTest(unittest.TestCase):
    """Brief files written before 0.3.1 have no published_at; they still load and dedupe the same."""

    def test_old_run_without_the_field_loads_and_dedupes(self) -> None:
        old = {"generated_at": "2026-10-04T07:00:00+02:00", "slot": "morning",
               "brief": {"news": [
                   {"source_ref": "https://example.org/same", "title": "Same story", "summary": "Same text"},
                   {"source_ref": "https://example.org/changed", "title": "Changed story", "summary": "Old text"},
               ]}}
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "2026-10-04-morning.json").write_text(json.dumps(old), encoding="utf-8")
            runs = history.load_history(Path(tmp), now=datetime(2026, 10, 4, 13, 0, tzinfo=UTC))
        self.assertEqual(len(runs), 1)
        stamp = "2026-10-04T09:00:00+00:00"
        current = [
            {"source_ref": "https://example.org/same", "title": "Same story", "summary": "Same text", "published_at": stamp},
            {"source_ref": "https://example.org/changed", "title": "Changed story", "summary": "New text", "published_at": stamp},
            {"source_ref": "https://example.org/new", "title": "New story", "summary": "x", "published_at": None},
        ]
        visible, changes = history.compare_with_history(current, runs)
        self.assertEqual((changes["new"], changes["updated"], changes["unchanged"]), (1, 1, 1))
        by_ref = {v["source_ref"]: v for v in visible}
        self.assertEqual(by_ref["https://example.org/changed"]["published_at"], stamp)
        self.assertEqual(by_ref["https://example.org/changed"]["change_status"], "updated")
        self.assertIsNone(by_ref["https://example.org/new"]["published_at"])

    def test_old_news_item_renders_as_new_this_run(self) -> None:
        rows = render._news_rows({"news": [{"source_ref": "https://example.org/a", "title": "A", "summary": "s"}]}, None)
        self.assertEqual(render._row_age(rows[0], NOW)[0], "new this run")


class RowAgeTest(unittest.TestCase):
    """The age chip: real age when dated, change state only when not, never negative."""

    def _age(self, published: object, change: str = "new") -> str:
        news = {"source_ref": "https://example.org/a", "title": "A", "summary": "s",
                "change_status": change, "published_at": published}
        return render._row_age(render._news_rows({"news": [news]}, None)[0], NOW)[0]

    def test_dated_rows_show_their_age(self) -> None:
        self.assertEqual(self._age((NOW - timedelta(hours=3)).isoformat()), "3 h ago")
        self.assertEqual(self._age((NOW - timedelta(days=2, hours=5)).isoformat(), "updated"), "2 d ago")

    def test_missing_or_garbage_date_keeps_the_change_state(self) -> None:
        self.assertEqual(self._age(None), "new this run")
        self.assertEqual(self._age("not a date"), "new this run")
        self.assertEqual(self._age(None, "updated"), "updated this run")

    def test_future_dated_is_just_now_never_negative(self) -> None:
        self.assertEqual(self._age((NOW + timedelta(minutes=7)).isoformat()), "just now")
        self.assertEqual(self._age((NOW + timedelta(days=3)).isoformat()), "just now")
        self.assertEqual(render._ago("2026-10-05", NOW), "today")  # a date-only clock-skew case

    def test_boundaries(self) -> None:
        cases = [(timedelta(seconds=5), "1 min ago"), (timedelta(seconds=3599), "59 min ago"),
                 (timedelta(hours=1), "1 h ago"), (timedelta(seconds=86399), "23 h ago"),
                 (timedelta(days=1), "1 d ago"), (timedelta(days=40), "40 d ago")]
        for delta, want in cases:
            with self.subTest(delta=delta):
                self.assertEqual(render._ago((NOW - delta).isoformat(), NOW), want)
        self.assertEqual(render._ago("2026-10-04", NOW), "today")
        self.assertEqual(render._ago("2026-10-01", NOW), "3 d ago")

    def test_rendered_row_shows_the_age_not_new_this_run(self) -> None:
        news = {"source_ref": "https://example.org/a", "title": "Dated story", "summary": "s",
                "change_status": "new", "published_at": (NOW - timedelta(hours=5)).isoformat()}
        row = render._news_rows({"news": [news]}, None)[0]
        row["rank"] = 1
        html = render._news_row(row, NOW)
        self.assertIn(">5 h ago<", html)
        self.assertNotIn("new this run", html)


class LiveFeedRowsTest(unittest.TestCase):
    """The Local / Economy fallback rows carry the feed's date too."""

    def test_feed_rows_carry_published(self) -> None:
        stamp = (datetime.now(UTC) - timedelta(hours=2)).isoformat()

        async def fake_fetch(url, label, max_items=6):  # noqa: ANN001
            return [_item("https://example.org/local", "Local story", stamp),
                    _item("https://example.org/undated", "Undated local", None)]

        with mock.patch.object(render, "fetch_rss_live", fake_fetch):
            rows = asyncio.run(render._feed_rows([("Local", "https://example.org/rss")], "local", None))
        self.assertEqual(rows[0]["published"], stamp)
        self.assertEqual(rows[1]["published"], "")
        now = datetime.now(UTC)
        self.assertEqual(render._row_age(rows[0], now)[0], "2 h ago")
        self.assertEqual(render._row_age(rows[1], now)[0], "live feed")


if __name__ == "__main__":
    unittest.main()
