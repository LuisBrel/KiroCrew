"""The same full-route presentation works when every destination name changes."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "skills" / "trip-planner" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import workspace  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"
REPLACEMENTS = {
    "Japan": "Portugal",
    "Tokyo": "Lisbon",
    "Kyoto": "Porto",
    "Osaka": "Faro",
    "Kanazawa": "Coimbra",
    "Asia/Tokyo": "Europe/Lisbon",
    "JP": "PT",
}


def _replace(value):
    if isinstance(value, dict):
        return {_replace(key): _replace(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace(item) for item in value]
    if isinstance(value, str):
        for old, new in REPLACEMENTS.items():
            value = value.replace(old, new)
    return value


class DestinationAgnosticTests(unittest.TestCase):
    def test_portugal_uses_the_same_model_with_no_japan_remaining(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            tripfix.add_full_comparison(root)
            base = root / "data" / "trips" / SLUG
            for name in (
                "request.json", "profile.json", "skeleton.json", "options.json",
                "plan.json", "stays.json",
            ):
                path = base / name
                path.write_text(
                    json.dumps(_replace(json.loads(path.read_text(encoding="utf-8"))),
                               ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
            sources = base / "sources.jsonl"
            rows = [json.loads(line) for line in sources.read_text(encoding="utf-8").splitlines() if line]
            sources.write_text(
                "".join(json.dumps(_replace(row), ensure_ascii=False) + "\n" for row in rows),
                encoding="utf-8",
            )

            result = workspace.check(SLUG)
            self.assertTrue(result["ok"], result["errors"])
            from render_trip_artifact import render

            rendered = render(SLUG)
            html = (base / "trip.html").read_text(encoding="utf-8")
            self.assertEqual(rendered["cities"], 3)
            for phrase in ("Portugal", "Lisbon", "Porto", "Faro", "Cities in play"):
                self.assertIn(phrase, html)
            for forbidden in ("Japan", "Tokyo", "Kyoto", "Osaka", "Kanazawa"):
                self.assertNotIn(forbidden, html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
