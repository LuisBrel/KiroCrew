"""Link heuristics fail closed on a URL that cannot be parsed (round 13 bug sweep)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sloplib.heuristics import detect_homoglyph_domains, detect_link_swap  # noqa: E402


class LinkSwapTests(unittest.TestCase):
    def test_matching_link_is_clean(self) -> None:
        self.assertEqual(detect_link_swap([("https://bank.example", "https://bank.example/login")]), [])

    def test_other_domain_is_flagged(self) -> None:
        self.assertEqual(detect_link_swap([("https://bank.example", "https://evil.example")]), ["link_mismatch"])

    def test_unparsable_href_is_flagged_not_skipped(self) -> None:
        self.assertEqual(detect_link_swap([("https://bank.example", "http://[evil.example/login")]),
                         ["link_mismatch"])

    def test_unparsable_display_is_flagged_not_skipped(self) -> None:
        self.assertEqual(detect_link_swap([("https://[bank.example", "https://bank.example")]),
                         ["link_mismatch"])


class HomoglyphTests(unittest.TestCase):
    def test_plain_domain_is_clean(self) -> None:
        self.assertEqual(detect_homoglyph_domains([("x", "https://example.com/a")]), [])

    def test_unparsable_href_is_flagged_not_skipped(self) -> None:
        self.assertEqual(detect_homoglyph_domains([("x", "https://[example.com/a")]), ["homoglyph_domain"])


if __name__ == "__main__":
    unittest.main()
