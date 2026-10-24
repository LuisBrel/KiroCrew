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
PORTUGAL = {
    "Japan": "Portugal",
    "Tokyo": "Lisbon",
    "Kyoto": "Porto",
    "Osaka": "Faro",
    "Kanazawa": "Coimbra",
    "Asia/Tokyo": "Europe/Lisbon",
    "JP": "PT",
}


def _replace(value, replacements: dict[str, str]):
    if isinstance(value, dict):
        return {
            _replace(key, replacements): _replace(item, replacements)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_replace(item, replacements) for item in value]
    if isinstance(value, str):
        for old, new in replacements.items():
            value = value.replace(old, new)
    return value


def _converted_workspace(
    root: Path, replacements: dict[str, str], country_codes: list[str]
) -> Path:
    tripfix.build(root)
    tripfix.add_full_comparison(root)
    base = root / "data" / "trips" / SLUG
    for name in (
        "request.json", "profile.json", "skeleton.json", "options.json",
        "plan.json", "stays.json",
    ):
        path = base / name
        converted = _replace(
            json.loads(path.read_text(encoding="utf-8")), replacements
        )
        if name == "profile.json":
            converted["country_codes"] = country_codes
        path.write_text(
            json.dumps(converted, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    sources = base / "sources.jsonl"
    rows = [
        json.loads(line)
        for line in sources.read_text(encoding="utf-8").splitlines()
        if line
    ]
    sources.write_text(
        "".join(
            json.dumps(_replace(row, replacements), ensure_ascii=False) + "\n"
            for row in rows
        ),
        encoding="utf-8",
    )
    return base


class DestinationAgnosticTests(unittest.TestCase):
    def test_portugal_uses_the_same_model_with_no_japan_remaining(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = _converted_workspace(root, PORTUGAL, ["PT"])

            result = workspace.check(SLUG)
            self.assertTrue(result["ok"], result["errors"])
            from render_trip_artifact import render

            rendered = render(SLUG, edition="full", _approval_verified=True)
            html = (base / "trip.html").read_text(encoding="utf-8")
            self.assertEqual(rendered["cities"], 3)
            for phrase in ("Portugal", "Lisbon", "Porto", "Faro", "Cities in play"):
                self.assertIn(phrase, html)
            for forbidden in ("Japan", "Tokyo", "Kyoto", "Osaka", "Kanazawa"):
                self.assertNotIn(forbidden, html)

    def test_an_island_region_uses_the_same_model(self) -> None:
        replacements = {
            "Japan": "Madeira",
            "Tokyo": "Funchal",
            "Kyoto": "Porto Santo",
            "Osaka": "Santana",
            "Kanazawa": "Calheta",
            "Asia/Tokyo": "Atlantic/Madeira",
            "JP": "PT",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = _converted_workspace(root, replacements, ["PT"])
            result = workspace.check(SLUG)
            self.assertTrue(result["ok"], result["errors"])
            from render_trip_artifact import render

            rendered = render(SLUG, edition="full", _approval_verified=True)
            html = (base / "trip.html").read_text(encoding="utf-8")
            self.assertEqual(rendered["cities"], 3)
            for phrase in ("Madeira", "Funchal", "Porto Santo", "Santana"):
                self.assertIn(phrase, html)
            for forbidden in ("Japan", "Tokyo", "Kyoto", "Osaka", "Kanazawa"):
                self.assertNotIn(forbidden, html)

    def test_a_multi_country_route_uses_the_same_model(self) -> None:
        replacements = {
            "Japan": "Portugal and Spain",
            "Tokyo": "Lisbon",
            "Kyoto": "Seville",
            "Osaka": "Faro",
            "Kanazawa": "Granada",
            "Asia/Tokyo": "Europe/Madrid",
            "JP": "PT",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = _converted_workspace(root, replacements, ["PT", "ES"])
            result = workspace.check(SLUG)
            self.assertTrue(result["ok"], result["errors"])
            from render_trip_artifact import render

            rendered = render(SLUG, edition="full", _approval_verified=True)
            html = (base / "trip.html").read_text(encoding="utf-8")
            self.assertEqual(rendered["cities"], 3)
            for phrase in ("Portugal and Spain", "Lisbon", "Seville", "Faro"):
                self.assertIn(phrase, html)
            for forbidden in ("Japan", "Tokyo", "Kyoto", "Osaka", "Kanazawa"):
                self.assertNotIn(forbidden, html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
