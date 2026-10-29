"""The in-app reader accepts only public pages attached to a stored brief."""

from __future__ import annotations

import json
import socket
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
APP = HERE.parent
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

from backend.article_reader import ArticleReader, ReadError, _fetch, _public_target  # noqa: E402
from backend.article_reader import MAX_BYTES, _fetch_once  # noqa: E402
from backend.core import PanelError  # noqa: E402
from backend.status import brief_detail  # noqa: E402


ARTICLE_HTML = """<!doctype html>
<html><head>
  <title>Why the kernel patch matters</title>
  <meta name="author" content="Ada Example">
  <meta property="article:published_time" content="2026-10-29T08:00:00Z">
</head><body>
  <nav>Navigation that should disappear</nav>
  <article>
    <h1>Why the kernel patch matters</h1>
    <p>A measured paragraph about scheduling.</p>
    <script>globalThis.evil = "raw HTML must not escape";</script>
    <p>Another paragraph with useful detail.</p>
    <ul><li>First point</li><li>Second point</li></ul>
  </article>
</body></html>"""


class ArticleReaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "personal-crew"
        self.rel = "data/briefs/2026-10-29-morning.json"
        brief = {
            "slot": "morning",
            "generated_at": "2026-10-29T08:30:00Z",
            "brief": {
                "news": [
                    {
                        "card_id": "story-a",
                        "title": "Saved title",
                        "summary": "Saved brief summary.",
                        "why": "Saved explanation.",
                        "source_ref": "https://news.example/article-a",
                        "verification": "verified_primary_source",
                    },
                    {
                        "card_id": "story-no-source",
                        "title": "No source",
                        "summary": "Still readable in the saved brief.",
                        "source_ref": "javascript:alert(1)",
                    },
                ],
            },
        }
        target = self.root / self.rel
        target.parent.mkdir(parents=True)
        target.write_text(json.dumps(brief), encoding="utf-8")

    def reader(self, fetched=None):
        return ArticleReader(self.root, fetch=fetched or (lambda url: (
            ARTICLE_HTML, "https://news.example/article-a", ARTICLE_HTML.encode("utf-8"),
        )))

    def test_reads_only_a_story_that_is_in_the_selected_brief(self):
        calls = []
        reader = self.reader(lambda url: calls.append(url) or (
            ARTICLE_HTML, "https://news.example/article-a", ARTICLE_HTML.encode("utf-8"),
        ))
        result = reader.read(self.rel, "story-a")
        self.assertEqual(calls, ["https://news.example/article-a"])
        self.assertTrue(result["available"])
        self.assertEqual(result["title"], "Why the kernel patch matters")
        self.assertEqual(result["byline"], "Ada Example")
        self.assertEqual(result["published_at"], "2026-10-29T08:00:00Z")
        self.assertGreaterEqual(result["chars"], 100)
        text = "\n".join(block["text"] for block in result["blocks"])
        self.assertIn("A measured paragraph", text)
        self.assertIn("Another paragraph", text)
        self.assertIn("First point", text)
        self.assertNotIn("Navigation", text)
        self.assertNotIn("globalThis.evil", text)
        self.assertNotIn("<p>", text)

    def test_unknown_story_missing_source_and_unreadable_page_fail_closed(self):
        with self.assertRaises(PanelError) as unknown:
            self.reader().read(self.rel, "not-in-this-brief")
        self.assertEqual((unknown.exception.code, unknown.exception.status), ("story_not_found", 404))

        with self.assertRaises(PanelError) as missing:
            self.reader().read(self.rel, "story-no-source")
        self.assertEqual((missing.exception.code, missing.exception.status), ("source_missing", 409))

        unavailable = self.reader(mock.Mock(side_effect=ReadError("Publisher refused access.")))
        with self.assertRaises(PanelError) as blocked:
            unavailable.read(self.rel, "story-a")
        self.assertEqual((blocked.exception.code, blocked.exception.status), ("reader_unavailable", 502))
        self.assertIn("Publisher refused access", blocked.exception.message)

    def test_duplicate_card_ids_get_distinct_story_targets(self):
        target = self.root / self.rel
        document = json.loads(target.read_text(encoding="utf-8"))
        document["brief"]["news"].append({
            "card_id": "story-a", "title": "Duplicate id",
            "source_ref": "https://news.example/article-c",
        })
        target.write_text(json.dumps(document), encoding="utf-8")
        projected = brief_detail(self.root, self.rel)
        self.assertEqual([story["id"] for story in projected["stories"]], ["story-a", "story-no-source", "story-a-3"])

    def test_unreadable_or_empty_html_is_not_reported_as_an_article(self):
        empty = "<html><body><nav>Only navigation</nav></body></html>"
        reader = self.reader(lambda _url: (empty, "https://news.example/article-a", empty.encode("utf-8")))
        with self.assertRaises(PanelError) as unavailable:
            reader.read(self.rel, "story-a")
        self.assertEqual(unavailable.exception.code, "reader_unavailable")

    def test_extracted_reader_text_has_hard_block_and_character_caps(self):
        paragraphs = "".join(f"<p>{index:03d} " + ("word " * 120) + "</p>" for index in range(200))
        html = "<html><head><title>Long page</title></head><body><article>" + paragraphs + "</article></body></html>"
        reader = self.reader(lambda _url: (html, "https://news.example/article-a", html.encode("utf-8")))
        result = reader.read(self.rel, "story-a")
        self.assertLessEqual(len(result["blocks"]), 160)
        self.assertLessEqual(result["chars"], 32_000)
        self.assertEqual(result["chars"], sum(len(block["text"]) for block in result["blocks"]))


class PublicTargetTests(unittest.TestCase):
    def test_public_http_and_https_targets_lose_the_fragment(self):
        with mock.patch("backend.article_reader.socket.getaddrinfo",
                        return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]):
            url, host, port, addresses = _public_target("https://Example.COM/story?q=1#comments")
        self.assertEqual(url, "https://Example.COM/story?q=1")
        self.assertEqual((host, port, addresses), ("example.com", 443, ("93.184.216.34",)))

    def test_private_and_non_public_destinations_are_refused(self):
        bad_urls = (
            "file:///etc/passwd",
            "https://user:password@example.com/story",
            "https://example.com:8443/story",
            "http://localhost/story",
            "http://router.local/story",
            "http://service.internal/story",
        )
        for url in bad_urls:
            with self.subTest(url=url), self.assertRaises(ReadError):
                _public_target(url)

        with mock.patch("backend.article_reader.socket.getaddrinfo",
                        return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))]):
            with self.assertRaises(ReadError):
                _public_target("https://looks-public.example/story")

    def test_every_dns_answer_must_be_public(self):
        answers = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.7", 443)),
        ]
        with mock.patch("backend.article_reader.socket.getaddrinfo", return_value=answers):
            with self.assertRaises(ReadError):
                _public_target("https://mixed.example/story")

    def test_redirects_are_bounded_and_each_destination_is_rechecked(self):
        redirect = ("", "https://public.example/a", b"", "https://public.example/b")
        complete = ("<html><article><p>%s</p></article></html>" % ("x" * 400),
                    "https://public.example/final", b"final", None)
        with (
            mock.patch("backend.article_reader._public_target",
                       return_value=("https://public.example/a", "public.example", 443, ("93.184.216.34",))),
            mock.patch("backend.article_reader._fetch_once", side_effect=[redirect, complete]) as fetch,
        ):
            text, final_url, data = _fetch("https://public.example/a")
        self.assertEqual((final_url, data), ("https://public.example/final", b"final"))
        self.assertIn("x" * 400, text)
        self.assertEqual(fetch.call_count, 2)

        with (
            mock.patch("backend.article_reader._public_target",
                       return_value=("https://public.example/a", "public.example", 443, ("93.184.216.34",))),
            mock.patch("backend.article_reader._fetch_once", return_value=redirect),
        ):
            with self.assertRaises(ReadError):
                _fetch("https://public.example/a")


class BoundedResponseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/large":
                    body = b"x" * (MAX_BYTES + 1)
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                elif self.path == "/pdf":
                    body = b"%PDF-1.7"
                    self.send_response(200)
                    self.send_header("Content-Type", "application/pdf")
                elif self.path == "/compressed":
                    body = b"not really gzip"
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Encoding", "gzip")
                else:
                    body = b"<html><body><article><p>Readable response.</p></article></body></html>"
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, _format, *_args):
                return

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(5)

    def fetch(self, path):
        port = self.server.server_address[1]
        url = f"http://public.example:{port}{path}"
        target = (url, "public.example", port, ("127.0.0.1",))
        with mock.patch("backend.article_reader._public_target", return_value=target):
            return _fetch_once(url)

    def test_html_is_returned_and_the_response_is_bounded(self):
        text, final_url, data, redirect = self.fetch("/html")
        self.assertIn("Readable response", text)
        self.assertEqual((final_url, redirect), ("http://public.example:" + str(self.server.server_address[1]) + "/html", None))
        self.assertLess(len(data), 1024)
        with self.assertRaises(ReadError):
            self.fetch("/large")

    def test_non_html_content_is_refused(self):
        with self.assertRaises(ReadError):
            self.fetch("/pdf")
        with self.assertRaises(ReadError):
            self.fetch("/compressed")


if __name__ == "__main__":
    unittest.main()
