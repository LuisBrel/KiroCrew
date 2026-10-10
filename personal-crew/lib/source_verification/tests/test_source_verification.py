from __future__ import annotations

import unittest

from source_verification import (
    age_days,
    extract_iso_dates,
    is_fresh,
    is_safe_http_url,
    is_safe_relative_path,
    parse_iso_date,
)


class SourceVerificationTests(unittest.TestCase):
    def test_dates_are_strict_and_calendar_aware(self):
        self.assertEqual(str(parse_iso_date("2026-08-21")), "2026-08-21")
        self.assertIsNone(parse_iso_date("2026-02-30"))
        self.assertIsNone(parse_iso_date("21/08/2026"))
        self.assertEqual(age_days("2026-08-21", "2026-08-20"), 1)

    def test_urls_reject_credentials_and_non_http_schemes(self):
        self.assertTrue(is_safe_http_url("https://example.com/docs"))
        self.assertFalse(is_safe_http_url("https://user:pass@example.com/docs"))
        self.assertFalse(is_safe_http_url("javascript:alert(1)"))
        self.assertFalse(is_safe_http_url("https://"))

    def test_relative_paths_reject_escape_and_absolute_locations(self):
        self.assertTrue(is_safe_relative_path("Course_Book.md"))
        self.assertTrue(is_safe_relative_path("notes/week-1.md"))
        self.assertFalse(is_safe_relative_path("../secrets.txt"))
        self.assertFalse(is_safe_relative_path("/tmp/source.md"))
        self.assertFalse(is_safe_relative_path("C:\\source.md"))
        self.assertFalse(is_safe_relative_path("C:source.md"))  # drive-relative (SE-PC2)
        self.assertFalse(is_safe_relative_path("c:/source.md"))
        self.assertTrue(is_safe_relative_path("notes/C:x.md"))  # a colon later is not a drive

    def test_freshness_and_text_date_extraction(self):
        self.assertTrue(is_fresh("2026-08-21", "2026-08-20", 7))
        self.assertFalse(is_fresh("2026-08-21", "2026-08-22", 7))
        self.assertFalse(is_fresh("2026-08-21", "2026-08-01", 7))
        self.assertEqual(
            extract_iso_dates("checked 2026-08-20; not 2026-08-20T10"),
            ["2026-08-20", "2026-08-20"],
        )


if __name__ == "__main__":
    unittest.main()
