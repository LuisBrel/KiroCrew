"""Offline contract tests for the Daily Brief phone reader."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from render_brief_artifact import MOBILE_READER_CSS, _render  # noqa: E402


ROW = {
    "category": "security",
    "title": "Kernel patch",
    "summary": "A concise summary remains readable in the compact reader.",
    "why": "Operators can prioritize a verified active-exploitation alert.",
    "evidence": "published by the source itself",
    "change": "NEW",
    "url": "https://example.com/kernel",
}
YOUTUBE_ROW = {
    "channel": "Example channel",
    "title": "Mobile reading demo",
    "takeaways": ["A compact row avoids page-width pressure on a phone."],
    "sections": [{"name": "Summary", "bullets": ["A compact row avoids page-width pressure on a phone."]}],
    "links": [{"label": "Source", "url": "https://example.com/source"}],
    "url": "https://www.youtube.com/watch?v=example",
    "published": "Today",
}



class ArtifactMobileReaderTests(unittest.TestCase):
    def test_rows_start_collapsed_on_every_screen(self) -> None:
        html = _render(
            [ROW], [], {}, generated="Saturday, September 19, 2026 · 14:47 CEST",
            slot="morning", curated=False,
        )

        # 0.3.0: every row starts collapsed (title, source, age, link and why stay
        # visible in the summary), so a phone needs no script to close them.
        self.assertIn('<details class="row news-row"', html)
        self.assertNotIn("<details open", html)
        self.assertIn("Operators can prioritize a verified active-exploitation alert.",
                      html.split("</summary>")[0])
        self.assertIn(MOBILE_READER_CSS, html)

    def test_phone_reader_has_readable_single_column_controls(self) -> None:
        html = _render(
            [ROW], [], {}, generated="Saturday, September 19, 2026 · 14:47 CEST",
            slot="morning", curated=False,
        )

        self.assertIn('.brief .jump,.brief .cats{flex-wrap:nowrap;overflow-x:auto', html)
        self.assertIn('.brief .jump a,.brief .cats button,.brief .tools button{flex:0 0 auto;min-height:44px}', html)
        self.assertIn('.brief .row>summary{grid-template-columns:28px minmax(0,1fr);min-height:56px', html)
        self.assertIn('.brief .row-title{font-size:16px;line-height:1.35}', html)
        self.assertIn('.brief .row-body{padding:12px}', html)


    def test_phone_reader_keeps_youtube_link_chips_in_a_scrollable_row(self) -> None:
        html = _render(
            [ROW], [YOUTUBE_ROW], {}, generated="Saturday, September 19, 2026 · 14:47 CEST",
            slot="morning", curated=False,
        )

        mobile_start = html.index(MOBILE_READER_CSS)
        mobile_end = mobile_start + len(MOBILE_READER_CSS)
        self.assertIn('<div class="yt-links">', html)
        self.assertIn('.brief .yt-links{flex-wrap:nowrap;overflow-x:auto}', html[mobile_start:mobile_end])
        # The desktop rule wraps the chips and comes first, so the phone rule overrides it.
        self.assertLess(html.index('.brief .yt-links{display:flex;flex-wrap:wrap;'), mobile_start)


if __name__ == "__main__":
    unittest.main()
