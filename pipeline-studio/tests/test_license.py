"""Pipeline Studio's licence (FOR-LUIS row 3, Luis's pick 2026-10-05: MIT) and the page's version string.

Declared the way the other MIT apps here do it: app.json `"license": "MIT"` (as agentic-voice-crew-bridge,
learning-hub, research-studio and venture-control) plus a LICENSE file in research-studio's
exact MIT text with a "<app> contributors" holder line.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
HOLDER = "Copyright (c) 2026 Pipeline Studio contributors"


def manifest():
    return json.loads((APP / "app.json").read_text(encoding="utf-8"))


class License(unittest.TestCase):
    def test_app_json_declares_mit(self):
        self.assertEqual(manifest().get("license"), "MIT")

    def test_license_file_is_the_mit_text_with_this_apps_holder(self):
        text = (APP / "LICENSE").read_text(encoding="utf-8")
        lines = text.splitlines()
        self.assertEqual(lines[0], "MIT License")
        self.assertEqual(lines[2], HOLDER)
        sibling = APP.parent / "research-studio" / "LICENSE"
        if sibling.is_file():
            reference = sibling.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[3:], reference[3:])

    def test_page_version_matches_app_json(self):
        page = (APP / "ui" / "dist" / "studio.mjs").read_text(encoding="utf-8")
        found = re.search(r"export const VERSION = '([^']+)';", page)
        self.assertEqual(found and found.group(1), "2.2.0")
        self.assertEqual(manifest()["version"], "2.2.0")


if __name__ == "__main__":
    unittest.main()
