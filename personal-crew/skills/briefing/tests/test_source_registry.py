"""The source registry is the one source map: these tests stop it drifting.

* every enabled registry source is configured in interests.yaml, and back;
* every load-bearing repo in ego-browser's LinkedIn discovery map (§1a) is in
  the registry, so the two skills cannot keep diverging copies (read-only check
  of a file this skill does not own);
* every entry is well formed.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import sys

import yaml

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
APP = SKILL.parents[1]
REGISTRY = yaml.safe_load((SKILL / "config" / "source-registry.yaml").read_text(encoding="utf-8"))
INTERESTS = yaml.safe_load((SKILL / "config" / "interests.yaml").read_text(encoding="utf-8"))
DISCOVERY = APP / "vendor-skills" / "ego-browser" / "references" / "linkedin" / "discovery.md"

FETCH = {"rss", "atom", "api", "page", "ego-browser"}
STATUS = {"enabled", "manual", "candidate", "unavailable"}
CADENCE = {"D", "W", "E"}
USED_BY = {"brief", "linkedin-discovery"}


def _sources(status: str | None = None, category: str | None = None) -> list[dict]:
    return [s for s in REGISTRY["sources"]
            if (status is None or s["status"] == status) and (category is None or s["category"] == category)]


def _repo(url: str) -> str:
    match = re.match(r"https://github\.com/([^/]+/[^/]+)/releases\.atom$", url)
    return match.group(1) if match else ""


class SchemaTests(unittest.TestCase):
    def test_every_entry_is_well_formed(self) -> None:
        ids = [s["id"] for s in REGISTRY["sources"]]
        self.assertEqual(len(ids), len(set(ids)), "duplicate ids")
        for s in REGISTRY["sources"]:
            with self.subTest(s["id"]):
                self.assertIn(s["category"], REGISTRY["categories"])
                self.assertIn(s["fetch"], FETCH)
                self.assertIn(s["status"], STATUS)
                self.assertIn(s["cadence"], CADENCE)
                self.assertTrue(set(s["used_by"]) <= USED_BY and s["used_by"])
                self.assertTrue(str(s["url"]).startswith("https://"))
                if s["status"] == "candidate":
                    self.assertIs(s.get("verified"), False, "a candidate is unverified until a live fetch")
                    self.assertTrue(s.get("why"), "a candidate says why it is worth adding")

    def test_no_enabled_source_needs_a_browser(self) -> None:
        browser_sources = [s for s in _sources("enabled") if s["fetch"] == "ego-browser"]
        self.assertTrue(browser_sources)
        self.assertEqual({s["category"] for s in browser_sources}, {"youtube"})
        self.assertEqual({s["id"] for s in browser_sources},
                         {"yt-worldofai", "yt-ai-explained", "yt-two-minute-papers"})

    def test_collector_sources_are_well_formed(self) -> None:
        from engine.brief.fetchers.collectors import COLLECTORS

        for s in REGISTRY["sources"]:
            if "collector" not in s:
                continue
            with self.subTest(s["id"]):
                self.assertIn(s["collector"], COLLECTORS)
                if s["collector"] == "lab_news":
                    re.compile(s["link_pattern"])
                if s["collector"] == "hf_org":
                    self.assertIn(f"author={s['hf_author']}", s["url"])

    def test_no_collector_source_is_enabled_without_a_live_capture(self) -> None:
        # G10-G12: a parser written offline must meet the live shape before the
        # source is switched on (scripts/capture_live_fixture.py, on the Mac).
        from engine.brief.fetchers.collectors import has_live_fixture

        offenders = [s["id"] for s in _sources("enabled") if s.get("collector") and not has_live_fixture(s)]
        self.assertEqual(offenders, [])

    def test_forum_sources_are_leads(self) -> None:
        # R12-B-D4: Reddit threads are tier 3, never news.
        reddit = [s for s in REGISTRY["sources"] if s["id"].startswith("reddit-")]
        self.assertTrue(reddit)
        self.assertTrue(all(s.get("lead") is True for s in reddit))


class InterestsConsistencyTests(unittest.TestCase):
    feeds = INTERESTS["feeds"]

    def test_rss_feeds_match_both_ways(self) -> None:
        configured = {f["url"] for f in self.feeds["rss"]}
        registered = {s["url"] for s in _sources("enabled")
                      if s["fetch"] == "rss" and s["category"] not in ("youtube", "github_releases")}
        self.assertEqual(configured - registered, set(), "in interests.yaml, missing from the registry")
        self.assertEqual(registered - configured, set(), "enabled in the registry, not in interests.yaml")

    def test_github_releases_match_both_ways(self) -> None:
        configured = set(self.feeds["github_releases"]["repos"])
        registered = {_repo(s["url"]) for s in _sources("enabled", "github_releases")}
        self.assertEqual(configured, registered)

    def test_youtube_channel_list_has_one_home(self) -> None:
        # Round 13: the list is the user's data/briefing/youtube-channels.json,
        # seeded from the registry; a second list in interests.yaml would drift.
        self.assertNotIn("channels", self.feeds["youtube"])
        from engine.brief.youtube_channels import seed_from_registry

        seed = seed_from_registry(SKILL / "config" / "source-registry.yaml")
        seeded_on = {e["handle"] for e in seed["channels"] if e["enabled"]}
        registered = {s.get("handle") for s in _sources("enabled", "youtube")}
        self.assertEqual(seeded_on, registered)
        self.assertIn("@aiexplained-official", registered)   # R12-B-D2
        self.assertIn("@TwoMinutePapers", registered)        # R12-B-D2
        for candidate in ("@YannicKilcher", "@DwarkeshPatel"):
            self.assertNotIn(candidate, registered)

    def test_enabled_channels_record_luis_yes(self) -> None:
        for s in _sources("enabled", "youtube"):
            if s["id"] != "yt-worldofai":
                self.assertIn("approved", s, s["id"])

    def test_youtube_sources_only_use_visible_browser_pages(self) -> None:
        youtube_sources = [s for s in REGISTRY["sources"] if s.get("category") == "youtube"]
        self.assertTrue(youtube_sources)
        for source in youtube_sources:
            with self.subTest(source=source["id"]):
                self.assertEqual(source["fetch"], "ego-browser")
                self.assertNotIn("/feeds/", source["url"])

    def test_subreddits_match_both_ways(self) -> None:
        configured = {f"https://www.reddit.com/r/{sub}/top.rss" for sub in self.feeds["reddit"]["subreddits"]}
        registered = {s["url"] for s in _sources("enabled") if s["id"].startswith("reddit-")}
        self.assertEqual(configured, registered)

    def test_every_rss_feed_declares_a_category(self) -> None:
        self.assertEqual([f["label"] for f in self.feeds["rss"] if not f.get("category")], [])


@unittest.skipUnless(DISCOVERY.is_file(), "ego-browser discovery map not present")
class DiscoveryMapDriftTest(unittest.TestCase):
    def test_discovery_map_points_at_the_registry(self) -> None:
        # Shared edit S1 (round 13): one source map, owned by briefing.
        section = DISCOVERY.read_text(encoding="utf-8").split("## 1. The source map", 1)[1].split("### 1a.", 1)[0]
        self.assertIn("`skills/briefing/config/source-registry.yaml` (owner: briefing)", " ".join(section.split()))

    def test_discovery_release_repos_are_all_registered(self) -> None:
        text = DISCOVERY.read_text(encoding="utf-8")
        row = next(line for line in text.splitlines() if line.startswith("| Release pages of the load-bearing repos"))
        listed = set(re.findall(r"`([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)`", row.split("for:", 1)[1]))
        registered = {_repo(s["url"]) for s in _sources(category="github_releases")}
        self.assertTrue(listed, "could not read the repo list from discovery.md")
        self.assertEqual(listed - registered, set(), "discovery.md §1a lists repos the registry lacks")


if __name__ == "__main__":
    unittest.main()
