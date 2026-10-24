"""Cultural field notes are sourced, readable and navigable on the ground."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import workspace  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"


def guide(place: str, evidence: str, *, url: str = "https://example.org/place") -> dict:
    return {
        "place": place,
        "kind": "day_trip" if place in {"Nara", "Osaka"} else "city",
        "url": url,
        "intro": f"A sourced introduction to {place}.",
        "history": f"The historical layers that shaped {place}.",
        "people_and_customs": f"How people use {place} today.",
        "daily_life": f"Small routines visible in everyday {place}.",
        "food_and_craft": f"Food and making in {place}.",
        "small_details": [
            f"A physical detail visible in {place}.",
            f"A sensory cue to notice in {place}.",
        ],
        "stories": [{
            "title": f"A living story from {place}",
            "type": "local_story",
            "text": f"A short, attributed local story about {place}.",
            "evidence": [evidence],
        }],
        "phrases": [{"phrase": "ありがとう", "pronunciation": "arigatou", "meaning": "thank you"}],
        "respect": ["Ask before photographing people or displays."],
        "talking_points": [
            f"What everyday life in {place} reveals.",
            f"Which craft or ritual still feels alive in {place}.",
        ],
        "micro_places": [{
            "name": f"{place} side street",
            "why": "A small place that rewards a slower look.",
            "url": "https://example.org/micro",
            "evidence": [evidence],
        }],
        "tell_it_in_60_seconds": f"Here is how to explain {place} in one minute.",
        "evidence": [evidence],
    }


class CultureGuideGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        tripfix.add_full_comparison(self.root)
        self.dir = self.root / "data" / "trips" / SLUG

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _add_guides(self) -> list[str]:
        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        skeleton = json.loads((self.dir / "skeleton.json").read_text(encoding="utf-8"))
        evidence = (self.dir / "sources.jsonl").read_text(encoding="utf-8").splitlines()[0]
        evidence_id = json.loads(evidence)["id"]
        expected = []
        for stop in skeleton.get("stops") or []:
            if stop.get("place"):
                expected.append(stop["place"])
            expected.extend(stop.get("day_trips") or [])
        plan["culture_guides"] = [guide(place, evidence_id) for place in dict.fromkeys(expected)]
        (self.dir / "plan.json").write_text(
            json.dumps(plan, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return list(dict.fromkeys(expected))

    def test_full_route_warns_when_selected_places_have_no_culture_guide(self) -> None:
        result = workspace.check(SLUG)
        self.assertTrue(result["ok"], result["errors"])
        self.assertTrue(any("culture guide missing for" in item for item in result["warnings"]))

    def test_complete_guides_remove_the_coverage_warning(self) -> None:
        self._add_guides()
        result = workspace.check(SLUG)
        self.assertTrue(result["ok"], result["errors"])
        self.assertFalse(any("culture guide missing for" in item for item in result["warnings"]))

    def test_culture_guide_requires_concrete_details_stories_and_evidence(self) -> None:
        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        evidence_id = json.loads(
            (self.dir / "sources.jsonl").read_text(encoding="utf-8").splitlines()[0]
        )["id"]
        bad = guide("Tokyo", evidence_id)
        bad["small_details"] = ["Nice atmosphere"]
        bad["stories"][0]["type"] = "certain-myth"
        bad["url"] = "http://localhost/private"
        bad["evidence"] = []
        plan["culture_guides"] = [bad]
        (self.dir / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("at least 2 small details" in error for error in errors), errors)
        self.assertTrue(any("type must be fact" in error for error in errors), errors)
        self.assertTrue(any("must use HTTPS" in error or "local hostname" in error for error in errors), errors)
        self.assertTrue(any("no evidence id" in error for error in errors), errors)


class CultureRenderTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        self.dir = self.root / "data" / "trips" / SLUG
        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        evidence_id = json.loads(
            (self.dir / "sources.jsonl").read_text(encoding="utf-8").splitlines()[0]
        )["id"]
        plan["culture_guides"] = [guide("Tokyo", evidence_id)]
        (self.dir / "plan.json").write_text(
            json.dumps(plan, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_pocket_renders_a_walk_and_talk_card(self) -> None:
        from render_trip_artifact import render

        payload = render(SLUG, edition="pocket")
        page = (self.root / payload["artifact"]).read_text(encoding="utf-8")
        self.assertIn("On location: cultural field notes", page)
        self.assertIn('data-place="Tokyo"', page)
        self.assertIn("In sixty seconds", page)
        self.assertIn("Small things worth noticing", page)
        self.assertIn("Tell your girlfriend", page)
        self.assertIn(
            "Small details are observation prompts; conversation points are prompts for interpretation.",
            page,
        )
        self.assertIn("local story", page)
        self.assertIn("Say it here", page)
        self.assertIn("culture-guide-card", page)
        self.assertIn(".culture-guide-card{break-inside:auto", page)
        self.assertIn("body.pocket .culture-guide-card{display:grid;", page)
        self.assertIn(
            "body.pocket .culture-guide-card{display:grid;"
            "grid-template-columns:repeat(2,minmax(0,1fr));"
            "gap:6px 10px;padding:8px 10px;border-radius:10px;"
            "font-size:8.4pt;line-height:1.25;overflow-wrap:anywhere;"
            "break-inside:auto;page-break-inside:auto}",
            page,
        )
        self.assertIn(
            "body.pocket .culture-grid,\n"
            "  body.pocket .culture-story-list,\n"
            "  body.pocket .culture-phrase-list,\n"
            "  body.pocket .culture-story-title,\n"
            "  body.pocket .culture-phrase-title{display:none}",
            page,
        )
        self.assertIn(
            "body.pocket .culture-guide-card>h4{page-break-after:avoid;"
            "break-after:avoid}",
            page,
        )
        self.assertIn(
            '<h4 class="culture-phrase-title">'
            '<span class="print-context">Tokyo · </span>Say it here</h4>',
            page,
        )
        self.assertIn("body.pocket .print-context{display:inline}", page)

    def test_place_names_have_official_or_map_links(self) -> None:
        from render_trip_artifact import render

        payload = render(SLUG, edition="pocket")
        page = (self.root / payload["artifact"]).read_text(encoding="utf-8")
        self.assertIn('class="place-link" href="https://example.org/place"', page)
        self.assertIn("https://www.google.com/maps/search/?api=1&amp;query=Kyoto", page)
        self.assertIn('<span class="map-hint">map</span>', page)
        self.assertIn('class="place-link"', page)
        self.assertIn(
            '<b><a class="place-link" href="https://example.org/venue">Tokyo (balanced)</a></b>',
            page,
        )

    def test_culture_edition_keeps_the_complete_walk_and_talk_notes(self) -> None:
        from render_trip_artifact import render

        render_path = self.dir / "render.json"
        before = render_path.read_text(encoding="utf-8") if render_path.is_file() else None
        payload = render(SLUG, edition="culture")
        page = (self.root / payload["artifact"]).read_text(encoding="utf-8")
        self.assertEqual(payload["edition"], "culture")
        self.assertEqual(payload["artifact"], f"data/trips/{SLUG}/trip-culture.html")
        self.assertIn('<body class="pocket culture">', page)
        self.assertIn("On-location cultural field guide", page)
        self.assertIn("History in context", page)
        self.assertIn("People and customs", page)
        self.assertIn("Daily life to notice", page)
        self.assertIn("Food, craft and local identity", page)
        self.assertIn("Stories and living memory", page)
        self.assertIn("Say it here", page)
        self.assertIn("body.culture .culture-grid{display:grid}", page)
        self.assertIn("body.culture .pocket-nav{display:none}", page)
        self.assertIn(
            '<p class="pocket-nav"><a href="trip-pocket.html">'
            'Return to the compact trip guide</a></p>',
            page,
        )
        self.assertTrue((self.dir / "render-culture.json").is_file())
        after = render_path.read_text(encoding="utf-8") if render_path.is_file() else None
        self.assertEqual(after, before, "the culture edition must not overwrite the pocket manifest")

    def test_pocket_links_to_the_generated_culture_edition(self) -> None:
        from render_trip_artifact import render

        render(SLUG, edition="culture")
        payload = render(SLUG, edition="pocket")
        page = (self.root / payload["artifact"]).read_text(encoding="utf-8")
        self.assertIn('<a href="trip-culture.html">Open the full culture guide</a>', page)

    def test_untrusted_culture_url_is_not_clickable(self) -> None:
        from render_trip_artifact import render

        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        plan["culture_guides"][0]["url"] = "javascript:alert(1)"
        (self.dir / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
        payload = render(SLUG, edition="pocket")
        page = (self.root / payload["artifact"]).read_text(encoding="utf-8")
        self.assertNotIn('href="javascript:', page)


if __name__ == "__main__":
    unittest.main()
