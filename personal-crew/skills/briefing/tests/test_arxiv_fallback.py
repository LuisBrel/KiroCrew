"""Offline tests for the arXiv fetcher's RSS fallback."""

from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from engine.brief.fetchers.arxiv import (  # noqa: E402
    _parse_arxiv_rss,
    fetch_arxiv_live,
)

RSS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>cs.AI updates on arXiv.org</title>
    <item>
      <title>Scaling Laws for Tool-Using Agents (arXiv:2609.00001v1 [cs.AI])</title>
      <link>https://arxiv.org/abs/2609.00001</link>
      <description>arXiv:2609.00001v1 Announce Type: new
Abstract: We study scaling laws for tool-using agents and find context length dominates.</description>
      <pubDate>Mon, 14 Sep 2026 00:00:00 -0400</pubDate>
    </item>
    <item>
      <title>A Second Paper (arXiv:2609.00002v1 [cs.AI])</title>
      <link>https://arxiv.org/abs/2609.00002</link>
      <description>arXiv:2609.00002v1 Announce Type: replace
Abstract: Replacement abstract.</description>
      <pubDate>Sun, 13 Sep 2026 00:00:00 -0400</pubDate>
    </item>
  </channel>
</rss>
"""

ATOM_XML = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <title>Fresh API Paper</title>
    <summary>From the API.</summary>
    <id>http://arxiv.org/abs/2609.00003v1</id>
    <link href="http://arxiv.org/abs/2609.00003v1"/>
    <published>2026-09-13T12:00:00Z</published>
  </entry>
</feed>
"""


class _Resp:
    def __init__(self, text: str, status: int = 200) -> None:
        self.text = text
        self.status_code = status

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _Client:
    """Stands in for httpx.AsyncClient: API and RSS answers are canned."""

    def __init__(
        self,
        *,
        api_status: int = 200,
        api_body: str = "",
        rss_status: int = 200,
        **_: object,
    ) -> None:
        self._api_status = api_status
        self._api_body = api_body
        self._rss_status = rss_status
        self.calls: list[str] = []

    async def __aenter__(self) -> "_Client":
        return self

    async def __aexit__(self, *_: object) -> bool:
        return False

    async def get(self, url: str, **_k: object) -> _Resp:
        self.calls.append(url)
        if "export.arxiv.org" in url:
            return _Resp(self._api_body, status=self._api_status)
        return _Resp(RSS_XML, status=self._rss_status)


def _run(client: _Client, **kwargs: object) -> list:
    with mock.patch("httpx.AsyncClient", lambda **kw: client):
        return asyncio.run(fetch_arxiv_live(**kwargs))


class ArxivFallbackTests(unittest.TestCase):
    def test_rss_parser_cleans_titles_summaries_and_dates(self) -> None:
        items = _parse_arxiv_rss(RSS_XML)
        self.assertEqual(len(items), 2)
        first = items[0]
        self.assertEqual(first.title, "Scaling Laws for Tool-Using Agents")
        self.assertNotIn("Announce Type", first.text)
        self.assertIn("scaling laws", first.text)
        self.assertEqual(first.source_ref, "https://arxiv.org/abs/2609.00001")
        raw = first.raw or {}
        self.assertEqual(raw.get("fetched_via"), "rss")
        self.assertTrue(str(raw.get("published_at")).startswith("2026-09-14"))

    def test_live_fetch_falls_back_to_rss_when_api_fails(self) -> None:
        client = _Client(api_status=503)
        items = _run(client, categories=["cs.AI", "cs.LG"], max_results=5)
        titles = [i.title for i in items]
        self.assertEqual(titles, ["Scaling Laws for Tool-Using Agents", "A Second Paper"])
        self.assertTrue(all(i.source_type == "arxiv" for i in items))
        self.assertTrue(any("export.arxiv.org" in url for url in client.calls))
        self.assertTrue(any("rss.arxiv.org/rss/cs.AI" in url for url in client.calls))

    def test_live_fetch_uses_the_api_when_it_works(self) -> None:
        client = _Client(api_status=200, api_body=ATOM_XML)
        items = _run(client, categories=["cs.AI"], max_results=5)
        self.assertEqual([i.title for i in items], ["Fresh API Paper"])
        self.assertEqual(items[0].source_ref, "https://arxiv.org/abs/2609.00003v1")
        self.assertFalse(any("rss.arxiv.org" in url for url in client.calls))

    def test_fallback_failure_surfaces_the_original_api_error(self) -> None:
        client = _Client(api_status=503, rss_status=500)
        with self.assertRaises(RuntimeError) as raised:
            _run(client, categories=["cs.AI"], max_results=5)
        self.assertIn("503", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
