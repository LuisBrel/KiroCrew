"""Offline tests for the GitHub fetchers: trending by stars gained, and releases.atom.

The trending fixture follows the public page's `article.Box-row` shape. It was
written offline; runbook step R12-B.4 replaces it with a captured live page.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from engine.brief.fetchers.github_releases import (  # noqa: E402
    fetch_github_releases_from_xml,
    is_repo_slug,
    release_feed_url,
)
from engine.brief.fetchers.github_trending import (  # noqa: E402
    fetch_github_trending_from_json,
    merge_trending,
    parse_trending_html,
    trending_page_url,
)
from engine.brief.verification import has_curated_anchor  # noqa: E402

TRENDING_PAGE = """
<html><body>
<article class="Box-row">
  <h2 class="h3 lh-condensed"><a href="/old-org/old-repo" data-view-component="true">
    <span class="text-normal">old-org /</span> old-repo</a></h2>
  <p class="col-9 color-fg-muted my-1 pr-4">A six-year-old repo that just shipped a release &amp; trended.</p>
  <div class="f6 color-fg-muted mt-2">
    <span itemprop="programmingLanguage">Python</span>
    <a href="/old-org/old-repo/stargazers" class="Link">48,210</a>
    <span class="d-inline-block float-sm-right">2,345 stars today</span>
  </div>
</article>
<article class="Box-row">
  <h2 class="h3 lh-condensed"><a href="/new-org/new-repo">new-org / new-repo</a></h2>
  <p class="col-9 color-fg-muted my-1 pr-4">Brand new.</p>
  <div class="f6 color-fg-muted mt-2">
    <a href="/new-org/new-repo/stargazers" class="Link">900</a>
    <span class="d-inline-block float-sm-right">612 stars today</span>
  </div>
</article>
<article class="Box-row"><p>no repo link here</p></article>
</body></html>
"""

RELEASES_ATOM = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="en-US">
  <id>tag:github.com,2008:https://github.com/vllm-project/vllm/releases</id>
  <title>Release notes from vllm</title>
  <entry>
    <id>tag:github.com,2008:Repository/1/v0.11.0</id>
    <updated>2026-09-30T12:00:00Z</updated>
    <link rel="alternate" type="text/html" href="https://github.com/vllm-project/vllm/releases/tag/v0.11.0"/>
    <title>v0.11.0</title>
    <content type="html">&lt;h2&gt;Highlights&lt;/h2&gt;&lt;p&gt;Default scheduler changed to chunked prefill.&lt;/p&gt;</content>
  </entry>
  <entry>
    <id>tag:github.com,2008:Repository/1/v0.10.2</id>
    <updated>2026-09-20T12:00:00Z</updated>
    <link rel="alternate" type="text/html" href="https://github.com/vllm-project/vllm/releases/tag/v0.10.2"/>
    <title>v0.10.2</title>
    <content type="html"></content>
  </entry>
  <entry>
    <title>v0.0.1</title>
    <link rel="alternate" href="http://evil.example/phish"/>
  </entry>
</feed>
"""


class TrendingPageTests(unittest.TestCase):
    def test_ranks_by_stars_gained_not_total_or_age(self) -> None:
        items = parse_trending_html(TRENDING_PAGE, "daily")
        self.assertEqual([i.title for i in items], ["old-org/old-repo", "new-org/new-repo"])
        top = items[0]
        self.assertEqual(top.raw["stars_gained"], 2345)
        self.assertEqual(top.raw["stars_total"], 48210)
        self.assertEqual(top.raw["language"], "Python")
        self.assertEqual(top.raw["mode"], "stars_gained")
        self.assertIn("+2345 stars today", top.text)
        self.assertIn("release & trended", top.text)
        self.assertTrue(has_curated_anchor(top, set()))

    def test_unparseable_page_yields_nothing_not_invented_rows(self) -> None:
        self.assertEqual(parse_trending_html("<html>rate limited</html>"), [])
        self.assertEqual(parse_trending_html(""), [])

    def test_merge_keeps_one_row_per_repo_with_the_higher_gain(self) -> None:
        daily = parse_trending_html(TRENDING_PAGE, "daily")
        python_only = parse_trending_html(TRENDING_PAGE.replace("612 stars today", "5,000 stars today"), "daily")
        merged = merge_trending([daily, python_only], max_items=10)
        self.assertEqual([i.title for i in merged], ["new-org/new-repo", "old-org/old-repo"])
        self.assertEqual(merged[0].raw["stars_gained"], 5000)

    def test_page_url_is_validated(self) -> None:
        self.assertEqual(trending_page_url("weekly", "Python"), "https://github.com/trending/python?since=weekly")
        self.assertEqual(trending_page_url(), "https://github.com/trending?since=daily")
        with self.assertRaises(ValueError):
            trending_page_url("yearly")
        with self.assertRaises(ValueError):
            trending_page_url("daily", "../../login")


class NewReposModeTests(unittest.TestCase):
    def test_search_api_items_are_labelled_new_repos_not_trending(self) -> None:
        payload = {"items": [{"full_name": "a/b", "html_url": "https://github.com/a/b", "description": "x",
                              "stargazers_count": 120, "language": "Rust", "created_at": "2026-09-29T00:00:00Z"}]}
        item = fetch_github_trending_from_json(json.dumps(payload))[0]
        self.assertEqual(item.raw["mode"], "new_repos")
        self.assertIn("New repository (created in the window)", item.text)
        self.assertNotIn("trending", item.text.casefold())


class ReleasesTests(unittest.TestCase):
    def test_parses_releases_and_drops_non_github_links(self) -> None:
        items = fetch_github_releases_from_xml(RELEASES_ATOM, "vllm-project/vllm", max_items=5)
        self.assertEqual([i.title for i in items], ["vllm-project/vllm v0.11.0", "vllm-project/vllm v0.10.2"])
        first = items[0]
        self.assertIn("chunked prefill", first.text)
        self.assertNotIn("<p>", first.text)
        self.assertEqual(first.raw["category"], "releases")
        self.assertEqual(first.raw["published_at"], "2026-09-30T12:00:00Z")
        self.assertEqual(first.raw["feed_url"], "https://github.com/vllm-project/vllm/releases.atom")
        self.assertTrue(has_curated_anchor(first, set()))
        self.assertIn("No release notes", items[1].text)

    def test_max_items_and_bad_xml(self) -> None:
        self.assertEqual(len(fetch_github_releases_from_xml(RELEASES_ATOM, "vllm-project/vllm", max_items=1)), 1)
        self.assertEqual(fetch_github_releases_from_xml(b"not xml", "a/b"), [])

    def test_repo_slugs_are_validated(self) -> None:
        self.assertTrue(is_repo_slug("ggml-org/llama.cpp"))
        for bad in ("../etc", "a/b/c", "a", "a/..", "https://github.com/a/b"):
            self.assertFalse(is_repo_slug(bad), bad)
        with self.assertRaises(ValueError):
            release_feed_url("a/b/c")


if __name__ == "__main__":
    unittest.main()
