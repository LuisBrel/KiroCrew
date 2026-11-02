"""The artifact: self-contained, cited, labelled — and readable offline."""

from __future__ import annotations

import copy
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"


class ArtifactTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        from render_trip_artifact import render

        self.result = render(SLUG, edition="full", _approval_verified=True)
        self.html = (self.root / "data" / "trips" / SLUG / "trip.html").read_text(encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _make_approval_ready(self) -> None:
        plan_path = self.root / "data" / "trips" / SLUG / "plan.json"
        plan = json.loads(plan_path.read_text(encoding="utf-8"))

        def remove_labels(value) -> None:
            if isinstance(value, dict):
                value.pop("unverified", None)
                for child in value.values():
                    remove_labels(child)
            elif isinstance(value, list):
                for child in value:
                    remove_labels(child)

        remove_labels(plan)
        plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
        sources_path = self.root / "data" / "trips" / SLUG / "sources.jsonl"
        rows = [
            json.loads(line)
            for line in sources_path.read_text(encoding="utf-8").splitlines()
            if line
        ]
        sources_path.write_text(
            "".join(
                json.dumps(row) + "\n"
                for row in rows
                if row.get("status") != "blocked"
            ),
            encoding="utf-8",
        )

    def test_it_writes_the_page_and_reports_counts(self) -> None:
        self.assertEqual(self.result["slug"], SLUG)
        # The reported path is relative to the app root and must never be absolute.
        self.assertFalse(Path(self.result["artifact"]).is_absolute())
        self.assertTrue((self.root / self.result["artifact"]).is_file())
        self.assertEqual(self.result["days"], 4)
        self.assertGreater(self.result["bytes"], 2000)
        self.assertTrue(self.result["blocked"])

    def test_it_carries_no_remote_asset_and_no_script(self) -> None:
        for forbidden in ("<script", "<link ", 'src="http', "@import", "url(http", "<iframe"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, self.html)

    def test_it_reads_without_css_support(self) -> None:
        stripped = html.unescape(re.sub(r"<[^>]+>", " ", self.html))
        for phrase in ("Tokyo", "Kyoto", "Sources & evidence", "Budget"):
            self.assertIn(phrase, stripped)

    def test_every_option_and_item_shows_its_source_and_date(self) -> None:
        self.assertIn("example.org/flight", self.html)
        self.assertIn("example.org/rail", self.html)
        self.assertIn("example.org/venue", self.html)
        self.assertIn("as of", self.html)
        self.assertIn("<th>Status</th>", self.html)
        self.assertNotIn("<th>Status · trust</th>", self.html)

    def test_owner_read_is_visibly_separate_from_fetched(self) -> None:
        self.assertIn("Read by the owner in their own browser", self.html)
        self.assertIn("Read while planning", self.html)
        owner_section = self.html.split("Read by the owner in their own browser", 1)[1]
        self.assertIn("example.org/owner-looked-here", owner_section)

    def test_a_blocked_source_is_shown_as_blocked_not_as_an_empty_row(self) -> None:
        self.assertIn("blocked", self.html)
        self.assertIn("example.org/blocked", self.html)

    def test_the_unverified_label_appears_inline(self) -> None:
        self.assertIn("⚠ unverified — call first", self.html)
        self.assertGreaterEqual(self.result["unverified_items"], 1)

    def test_the_unknown_spend_line_is_printed(self) -> None:
        self.assertIn("Not knowable from here", self.html)
        self.assertIn("card FX spread", self.html)

    def test_historical_evidence_is_separate_from_current_sources(self) -> None:
        path = self.root / "data" / "trips" / SLUG / "sources.jsonl"
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
        rows[0]["superseded_reason"] = "earlier route, retained for audit"
        path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
        from render_trip_artifact import render

        rendered_page = render(SLUG, edition="full", _approval_verified=True)
        html = (self.root / rendered_page["artifact"]).read_text(encoding="utf-8")
        self.assertIn("Historical sources retained for audit", html)
        self.assertIn("earlier route, retained for audit", html)
        rendered = json.loads(
            (self.root / "data" / "trips" / SLUG / "render.json").read_text(encoding="utf-8")
        )
        self.assertEqual(rendered["historical_evidence"], 1)

    def test_the_route_diagram_is_inline_svg(self) -> None:
        self.assertIn('class="trip-summary"', self.html)
        self.assertIn("<svg", self.html)
        self.assertIn("ordered journey", self.html)
        self.assertIn("RAIL · 2 h 20 min", self.html)
        self.assertIn("City ledger", self.html)
        self.assertIn('class="route-stop-grid"', self.html)
        self.assertIn('class="route-stop-card"', self.html)
        self.assertIn('data-place="Tokyo"', self.html)

    def test_a_plan_card_uses_a_readable_route_line_not_a_shrunken_atlas(self) -> None:
        from render_trip_artifact import _plan_route_line

        html = _plan_route_line({
            "stops": [
                {"place": "Tokyo", "nights": 3},
                {"place": "Kyoto", "nights": 4},
                {"place": "Osaka", "nights": 3},
            ],
            "legs": [
                {"from": "Tokyo", "to": "Kyoto", "mode": "rail", "minutes": 140},
                {"from": "Kyoto", "to": "Osaka", "mode": "rail", "minutes": 30},
            ],
        })
        self.assertIn('class="plan-route-line"', html)
        self.assertIn('data-place="Tokyo"', html)
        self.assertIn("3 nights", html)
        self.assertIn("2h20", html)
        self.assertNotIn("<svg", html)

    def test_leg_cards_derive_duration_when_only_iso_endpoints_are_present(self) -> None:
        from render_trip_artifact import _route_leg_cards

        html = _route_leg_cards([{
            "from": "Tokyo", "to": "Kyoto", "mode": "rail",
            "depart": "2027-03-24T09:00+09:00",
            "arrive": "2027-03-24T11:20+09:00",
            "arrival_date": "2027-03-24",
            "tz_offset": "+09:00",
        }], {})
        self.assertIn("2 h 20 min", html)
        self.assertNotIn("? min", html)

    def test_the_pitch_cites_evidence(self) -> None:
        self.assertIn("Why this plan", self.html)
        self.assertIn("src_0001", self.html)
        self.assertIn('class="reason-list"', self.html)
        self.assertIn('class="reason-card"', self.html)

    def test_booking_details_are_split_into_named_facts(self) -> None:
        self.assertIn('class="booking-facts"', self.html)
        self.assertIn("<b>No-show</b>", self.html)

    def test_the_cli_renders_the_same_page(self) -> None:
        trip_dir = self.root / "data" / "trips" / SLUG
        (trip_dir / "trip.html").unlink()
        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "render", SLUG],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["edition"], "pocket")
        self.assertEqual(payload["days"], 4)
        self.assertEqual(payload["artifact"], f"data/trips/{SLUG}/trip-pocket.html")
        self.assertTrue((self.root / payload["artifact"]).is_file())
        self.assertFalse((trip_dir / "trip.html").exists())
        self.assertFalse(Path(payload["artifact"]).is_absolute())

    def test_pocket_review_does_not_link_to_a_full_edition_that_was_not_generated(self) -> None:
        trip_dir = self.root / "data" / "trips" / SLUG
        (trip_dir / "trip.html").unlink()
        from render_trip_artifact import render

        payload = render(SLUG, edition="pocket")
        pocket = (self.root / payload["artifact"]).read_text(encoding="utf-8")
        self.assertNotIn('href="trip.html"', pocket)
        self.assertIn("available on request after review", pocket)

    def test_pocket_review_hides_a_full_edition_without_final_approval(self) -> None:
        trip_dir = self.root / "data" / "trips" / SLUG
        self.assertTrue((trip_dir / "trip.html").is_file())
        self.assertFalse((trip_dir / "final-approval.json").exists())
        from render_trip_artifact import render

        payload = render(SLUG, edition="pocket")
        pocket = (self.root / payload["artifact"]).read_text(encoding="utf-8")
        self.assertNotIn('href="trip.html"', pocket)
        self.assertIn("available on request after review", pocket)

    def test_print_layout_keeps_route_and_contact_cards_whole(self) -> None:
        for selector in (
            ".route-stop-card",
            ".leg-card",
            ".custom-choice",
            ".dependency-card",
            ".pocket-stay-card",
        ):
            with self.subTest(selector=selector):
                self.assertIn(selector, self.html)
        self.assertIn(
            ".route-stop-card,.leg-card,.custom-choice,.dependency-card,"
            ".pocket-stay-card,.trip-summary",
            self.html,
        )
        self.assertIn("page-break-inside:avoid;break-inside:avoid", self.html)

    def test_pocket_edition_keeps_the_programme_and_defers_the_audit_material(self) -> None:
        from render_trip_artifact import render

        payload = render(SLUG, edition="pocket")
        pocket = (self.root / payload["artifact"]).read_text(encoding="utf-8")
        self.assertEqual(payload["edition"], "pocket")
        self.assertEqual(payload["artifact"], f"data/trips/{SLUG}/trip-pocket.html")
        self.assertIsNone(payload["provenance"])
        self.assertIn('<body class="pocket">', pocket)
        self.assertIn("Pocket field guide", pocket)
        self.assertIn("4 ground-programme days after the overnight outbound · 7 hotel nights.", pocket)
        self.assertIn("Evidence and full comparisons", pocket)
        self.assertIn("<h2>Holiday programme at a glance</h2>", pocket)
        self.assertEqual(pocket.count('class="daycard"'), 4)
        self.assertGreaterEqual(pocket.count('class="pocket-pace"'), 8)
        self.assertNotIn('class="pace-card"', pocket)
        self.assertNotIn("Choose the shape of the trip", pocket)
        self.assertNotIn("<h2>Options compared</h2>", pocket)
        self.assertIn("body.pocket .evidence-section{display:none}", pocket)
        self.assertIn(
            "body.pocket .daycard{page-break-before:auto;break-before:auto;"
            "page-break-inside:auto;break-inside:auto}",
            pocket,
        )
        self.assertIn(
            "body.pocket .day-swaps{page-break-before:auto;break-before:auto}",
            pocket,
        )
        self.assertIn("body.pocket .daycard .booking-facts", pocket)
        self.assertEqual(pocket.count('class="day-source-line"'), 4)

    def test_cli_can_write_the_pocket_edition(self) -> None:
        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "render", SLUG, "--edition", "pocket"],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["edition"], "pocket")
        self.assertTrue((self.root / payload["artifact"]).is_file())

    def test_cli_can_write_the_culture_edition_without_full_approval(self) -> None:
        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "render", SLUG, "--edition", "culture"],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["edition"], "culture")
        self.assertTrue(payload["artifact"].endswith("/trip-culture.html"))
        self.assertTrue((self.root / payload["artifact"]).is_file())

    def test_full_cli_requires_recorded_owner_approval_for_current_inputs(self) -> None:
        trip_dir = self.root / "data" / "trips" / SLUG
        (trip_dir / "trip.html").unlink()
        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
        refused = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "render", SLUG, "--edition", "full"],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertIn("approve-final", refused.stdout)
        self._make_approval_ready()
        approved = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "approve-final", SLUG,
             "--approved", "I approve this route, price and location set"],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(approved.returncode, 0, approved.stdout + approved.stderr)
        rendered = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "render", SLUG, "--edition", "full"],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(rendered.returncode, 0, rendered.stdout + rendered.stderr)
        self.assertEqual(json.loads(rendered.stdout)["edition"], "full")

    def test_direct_renderer_entrypoint_cannot_bypass_final_approval(self) -> None:
        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
        refused = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "render_trip_artifact.py"), SLUG],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertIn("approve-final", refused.stdout)

    def test_low_level_full_render_defaults_to_the_owner_gate(self) -> None:
        from render_trip_artifact import RenderError, render

        with self.assertRaisesRegex(RenderError, "approve-final"):
            render(SLUG, edition="full")

    def test_full_cli_refuses_after_approved_inputs_change(self) -> None:
        self._make_approval_ready()
        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
        approved = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "approve-final", SLUG,
             "--approved", "I approve this route, price and location set"],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(approved.returncode, 0, approved.stdout + approved.stderr)
        plan_path = self.root / "data" / "trips" / SLUG / "plan.json"
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        plan["pitch"][0]["sentence"] += " Changed after approval."
        plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
        refused = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "render", SLUG, "--edition", "full"],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertIn("changed after final approval", refused.stdout)

    def test_full_cli_refuses_after_evidence_or_stays_change(self) -> None:
        self._make_approval_ready()
        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
        approved = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "approve-final", SLUG,
             "--approved", "I approve this route, price and location set"],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(approved.returncode, 0, approved.stdout + approved.stderr)
        stays_path = self.root / "data" / "trips" / SLUG / "stays.json"
        stays_path.write_text("{}\n", encoding="utf-8")
        refused = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "render", SLUG, "--edition", "full"],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertIn("stays.json changed after final approval", refused.stdout)

    def test_final_edition_rechecks_freshness_after_approval(self) -> None:
        from tripdesk import workspace

        self._make_approval_ready()
        workspace.approve_final(SLUG, "I approve this route, price and location set")
        with mock.patch.object(workspace, "is_fresh", return_value=False):
            problem = workspace.final_approval_problem(SLUG)
        self.assertIn("refresh stale price, venue or advisory evidence", problem)

    def test_final_approval_refuses_stale_price_evidence(self) -> None:
        sources_path = self.root / "data" / "trips" / SLUG / "sources.jsonl"
        rows = [json.loads(line) for line in sources_path.read_text(encoding="utf-8").splitlines() if line]
        priced = next(row for row in rows if row.get("price"))
        priced["retrieved_at"] = "2020-01-01T00:00:00+00:00"
        priced["price"]["as_of"] = "2020-01-01"
        sources_path.write_text(
            "".join(json.dumps(row) + "\n" for row in rows),
            encoding="utf-8",
        )
        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
        refused = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "approve-final", SLUG,
             "--approved", "I approve this route, price and location set"],
            capture_output=True, text=True, env=env, cwd=str(APP),
        )
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertIn("refresh price, venue or advisory evidence", refused.stdout)

    def test_final_approval_refuses_current_blocked_or_unverified_facts(self) -> None:
        from tripdesk import workspace

        with self.assertRaisesRegex(ValueError, "blocked or unverified"):
            workspace.approve_final(SLUG, "I approve this route, price and location set")


class CustomizationAndDependencyTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        self.dir = self.root / "data" / "trips" / SLUG

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_pocket_shows_informed_choices_and_required_dependencies(self) -> None:
        path = self.dir / "plan.json"
        plan = json.loads(path.read_text(encoding="utf-8"))
        plan["customization"] = {
            "choices": [{
                "topic": "Pace",
                "choice": "Two bases with more local evening time",
                "why": "The discovery scan showed the transfers would otherwise dominate.",
            }]
        }
        plan["dependencies"] = [{
            "kind": "registration",
            "name": "smartEX",
            "provider": "JR Central",
            "why": "Needed to check the member fare for the selected date.",
            "url": "https://smart-ex.jp/en/",
            "status": "registered",
            "owner": "traveller",
            "contact": "Official ticket desk",
            "next_action": "Sign in and compare the date-specific fare.",
            "evidence": ["src_0001"],
        }]
        path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
        from render_trip_artifact import render

        payload = render(SLUG, edition="pocket")
        page = (self.root / payload["artifact"]).read_text(encoding="utf-8")
        self.assertIn("Customized for this trip", page)
        self.assertIn("Two bases with more local evening time", page)
        self.assertIn(
            "Two bases with more local evening time"
            '<p class="meta">The discovery scan showed the transfers would otherwise dominate.</p>'
            "</dd>",
            page,
        )
        self.assertIn("Accounts, contacts &amp; registrations", page)
        self.assertIn("JR Central", page)
        self.assertIn("registered", page)
        self.assertIn("Sign in and compare the date-specific fare.", page)

    def test_dependency_status_is_validated(self) -> None:
        path = self.dir / "plan.json"
        plan = json.loads(path.read_text(encoding="utf-8"))
        plan["dependencies"] = [{
            "kind": "registration",
            "name": "Example",
            "provider": "Example Company",
            "why": "Needed for the booking.",
            "status": "done",
            "owner": "traveller",
            "next_action": "Review it.",
        }]
        path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
        from tripdesk import workspace

        result = workspace.check(SLUG)
        self.assertFalse(result["ok"])
        self.assertTrue(any("status must be one of" in error for error in result["errors"]))

    def test_dependency_links_must_be_public_https_without_credentials(self) -> None:
        from tripdesk import workspace

        path = self.dir / "plan.json"
        plan = json.loads(path.read_text(encoding="utf-8"))
        base = {
            "kind": "registration",
            "name": "Example",
            "provider": "Example Company",
            "why": "Needed for the booking.",
            "status": "needed",
            "owner": "traveller",
            "next_action": "Review it.",
        }
        for url, expected in (
            ("http://example.com", "must use HTTPS"),
            ("https://localhost/private", "must not use a local hostname"),
            ("https://127.0.0.1/private", "must not use a private"),
            ("https://user:secret@example.com/", "without credentials"),
        ):
            with self.subTest(url=url):
                plan["dependencies"] = [{**base, "url": url}]
                path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
                result = workspace.check(SLUG)
                self.assertFalse(result["ok"])
                self.assertTrue(any(expected in error for error in result["errors"]))
        plan["dependencies"] = [{**base, "url": "https://example.com/tickets"}]
        path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
        self.assertTrue(workspace.check(SLUG)["ok"])

    def test_customization_choices_are_capped_at_six(self) -> None:
        from tripdesk import workspace

        path = self.dir / "plan.json"
        plan = json.loads(path.read_text(encoding="utf-8"))
        plan["customization"] = {
            "choices": [
                {"topic": f"Topic {index}", "choice": "A", "why": "Because."}
                for index in range(7)
            ]
        }
        path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
        result = workspace.check(SLUG)
        self.assertFalse(result["ok"])
        self.assertTrue(any("more than 6 choices" in error for error in result["errors"]))


class WhereToSleepTests(unittest.TestCase):
    """The stay comparison has to reach the page, not only the terminal that ran it."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        self.dir = self.root / "data" / "trips" / SLUG
        self.env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"),
                    "PYTHONDONTWRITEBYTECODE": "1"}

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _render(self) -> str:
        from render_trip_artifact import render

        render(SLUG, edition="full", _approval_verified=True)
        return (self.dir / "trip.html").read_text(encoding="utf-8")

    def _compare(self) -> None:
        as_of = "2026-10-15"
        candidates = self.root / "candidates.json"
        candidates.write_text(json.dumps({
            "nights": 4, "party": 2, "currency": "EUR", "preferences": {"private": True},
            "candidates": [
                {"kind": "hostel", "name": "Dorm bed", "basis": "per_person_per_night",
                 "price": {"amount": 20, "currency": "EUR", "as_of": as_of}},
                {"kind": "private-room", "name": "Room in a home", "basis": "per_night",
                 "price": {"amount": 45, "currency": "EUR", "as_of": as_of},
                 "image": {
                     "url": "https://example.org/room-photo",
                     "alt": "Room in a home",
                     "credit": "Listing photo",
                 }},
                {"kind": "hotel", "name": "Hotel", "basis": "per_night",
                 "price": {"amount": 120, "currency": "EUR", "as_of": as_of}},
            ],
        }), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "trip.py"), "stay", SLUG, "--candidates", str(candidates)],
            capture_output=True, text=True, env=self.env, cwd=str(APP),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_a_plan_without_a_stay_comparison_has_no_section(self) -> None:
        self.assertNotIn("Where to sleep", self._render())

    def test_the_comparison_is_written_to_the_workspace(self) -> None:
        self._compare()
        written = json.loads((self.dir / "stays.json").read_text(encoding="utf-8"))
        self.assertEqual(written["nights"], 4)
        self.assertEqual(written["choice"]["kind"], "private-room")
        self.assertEqual(written["choice"]["image"]["url"], "https://example.org/room-photo")
        # Ranked cheapest first: the dorm is the cheapest and was still ruled out.
        self.assertEqual([row["kind"] for row in written["candidates"]], ["hostel", "private-room", "hotel"])
        self.assertEqual(written["disqualified"][0]["kind"], "hostel")

    def test_the_page_carries_every_kind_compared_and_the_choice(self) -> None:
        self._compare()
        html = self._render()
        self.assertIn("Where to sleep", html)
        # The stay's whole total for this party, not its nightly rate.
        for phrase in ("private-room", "hostel", "hotel", "Room in a home", "180.0", "22.5",
                       "ruled out", "shared room", "20 cheaper", "Photo and listing"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, html)

    def test_the_pocket_edition_keeps_only_the_chosen_route_stays(self) -> None:
        self._compare()
        group = json.loads((self.dir / "stays.json").read_text(encoding="utf-8"))
        group["plan_id"] = "opt-tokyo-kyoto"
        group["city"] = "Tokyo"
        group["checkin"] = "2027-03-21"
        group["checkout"] = "2027-03-25"
        other = copy.deepcopy(group)
        other["plan_id"] = "opt-kyoto-only"
        other["choice"]["name"] = "Wrong route hotel"
        (self.dir / "stays.json").write_text(
            json.dumps({"stays": [group, other]}), encoding="utf-8"
        )
        from render_trip_artifact import render

        render(SLUG, edition="pocket")
        pocket = (self.dir / "trip-pocket.html").read_text(encoding="utf-8")
        self.assertEqual(pocket.count('class="pocket-stay-card"'), 1)
        self.assertIn("Room in a home", pocket)
        self.assertNotIn("Wrong route hotel", pocket)

    def test_a_candidate_photo_is_a_link_not_a_remote_image(self) -> None:
        self._compare()
        html = self._render()
        self.assertIn('href="https://example.org/room-photo"', html)
        self.assertNotIn('src="https://example.org/room-photo"', html)
        self.assertIn("Listing photo", html)

    def test_the_provenance_note_names_the_stay_and_what_it_beat(self) -> None:
        self._compare()
        self._render()
        note = (self.dir / "PROVENANCE.md").read_text(encoding="utf-8")
        self.assertIn("## Where to sleep", note)
        self.assertIn("Room in a home", note)
        self.assertIn("the cheapest of the 3 compared was not taken", note)


class HostileContentTests(unittest.TestCase):
    """The page is published and it asserts it is script-free — so prove it with hostile data.

    `url` is an allow-listed field that leaves an untrusted page, and a booking dict can
    come from a writer or a page: both are attacker-influenced by the time they reach the
    renderer.
    """

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        self.dir = self.root / "data" / "trips" / SLUG

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _render(self) -> str:
        from render_trip_artifact import render

        render(SLUG, edition="full", _approval_verified=True)
        return (self.dir / "trip.html").read_text(encoding="utf-8")

    def test_a_hostile_booking_key_cannot_put_a_tag_in_the_page(self) -> None:
        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        plan["days"][0]["variants"]["balanced"]["items"][0]["booking"] = {
            "<script>alert(9)</script>": "ok",
            "<img src=x onerror=alert(1)>": "v",
        }
        (self.dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        html = self._render()
        self.assertNotIn("<script", html)
        self.assertNotIn("<img ", html)
        self.assertIn("&lt;script&gt;alert(9)&lt;/script&gt;", html)

    def test_a_javascript_url_is_shown_as_text_not_as_a_link(self) -> None:
        log = self.dir / "sources.jsonl"
        rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]
        rows[0]["url"] = "javascript:alert(document.domain)"
        log.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        html = self._render()
        self.assertNotIn('href="javascript:', html)
        self.assertIn("not linkable", html)
        self.assertIn("javascript:alert", html, "the source is still named, just not clickable")

    def test_a_number_on_a_card_carries_the_record_s_read_date_not_the_plan_s_claim(self) -> None:
        """The plan's own `as_of` is unchecked; the record's read date is the fact."""
        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        plan["days"][0]["variants"]["balanced"]["items"][0]["cost"] = {
            "amount": 7.5, "currency": "EUR", "as_of": "2031-07-04"}
        (self.dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        html = self._render()
        # The fixture stamps its records with the day it runs (`tripfix.TODAY`), so the
        # expected date is that one. A literal date here made the test expire at the next
        # UTC midnight: it asserted the day the test was written, not the fixture's day.
        self.assertIn(f"read {tripfix.TODAY[:10]}", html, "the day the cited record was read")
        self.assertNotIn("read 2031-07-04", html, "a week that has not happened is not a read date")

    def test_a_budget_total_of_the_wrong_type_does_not_crash_the_renderer(self) -> None:
        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        plan["budget"]["total"] = "about 2900, mostly quoted"
        (self.dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        html = self._render()
        self.assertIn("about 2900, mostly quoted", html)

    def test_a_research_first_budget_renders_as_a_choice_not_a_blank_amount(self) -> None:
        request = json.loads((self.dir / "request.json").read_text(encoding="utf-8"))
        request["budget"] = {"currency": "EUR", "basis": "research_first"}
        (self.dir / "request.json").write_text(json.dumps(request), encoding="utf-8")
        html = self._render()
        self.assertIn("budget to be chosen from the researched price bands", html)
        self.assertNotIn("budget  EUR", html)

    def test_a_recorded_image_whose_file_is_gone_keeps_its_credit_on_the_page(self) -> None:
        media_dir = self.dir / "media"
        media_dir.mkdir(parents=True, exist_ok=True)
        media_dir.joinpath("attribution.jsonl").write_text(json.dumps({
            "file": "gone.png", "licence": "CC-BY", "author": "A. Person",
            "source_url": "https://example.org/g", "retrieved_at": "2026-10-15T00:00:00+00:00",
        }) + "\n", encoding="utf-8")
        html = self._render()
        self.assertIn("Images recorded, not shown", html)
        self.assertIn("gone.png", html)
        self.assertIn("A. Person", html)

    def test_an_image_with_no_recorded_licence_is_never_embedded(self) -> None:
        media_dir = self.dir / "media"
        media_dir.mkdir(parents=True, exist_ok=True)
        media_dir.joinpath("a.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        media_dir.joinpath("attribution.jsonl").write_text(json.dumps({
            "file": "a.png", "source_url": "https://example.org/a", "retrieved_at": "2026-10-15T00:00:00+00:00",
        }) + "\n", encoding="utf-8")
        html = self._render()
        self.assertNotIn("data:image/png;base64,", html)
        # ...and the dropped picture is named rather than vanishing: a plan that had counted
        # on an image should say why it is not there.
        self.assertIn("Images recorded, not shown", html)
        self.assertIn("states no licence", html)

    def test_a_workspace_the_checker_refuses_is_not_rendered(self) -> None:
        # A `request.json` that is a list used to publish a page whose header read
        # "from · window → · 0 travellers · budget ()".
        (self.dir / "request.json").write_text("[1, 2, 3]", encoding="utf-8")
        from render_trip_artifact import RenderError, render

        with self.assertRaises(RenderError) as caught:
            render(SLUG, edition="full", _approval_verified=True)
        self.assertIn("not a readable intake", str(caught.exception))

    def test_a_hostile_stays_json_is_refused_by_name(self) -> None:
        # This legacy fixture does not require the new full-route stay gate, so a hand-edited
        # key used to take the whole artifact down with `AttributeError` instead of a refusal.
        from render_trip_artifact import RenderError, render

        for payload in ('{"candidates": {"Airbnb": 1}}', '{"candidates": ["a string"]}', "{ half a line"):
            with self.subTest(payload=payload):
                (self.dir / "stays.json").write_text(payload, encoding="utf-8")
                with self.assertRaises(RenderError) as caught:
                    render(SLUG, edition="full", _approval_verified=True)
                self.assertIn("stays.json", str(caught.exception))

    def test_an_unreadable_comparison_is_not_quietly_dropped(self) -> None:
        from render_trip_artifact import RenderError, render

        (self.dir / "stays.json").write_text('{"candidates": []}', encoding="utf-8")
        render(SLUG, edition="full", _approval_verified=True)
        (self.dir / "stays.json").write_text("{ truncated", encoding="utf-8")
        with self.assertRaises(RenderError):
            render(SLUG, edition="full", _approval_verified=True)

    def test_the_budget_total_carries_the_dates_of_its_lines(self) -> None:
        html = self._render()
        self.assertIn("a sum of the lines above", html)

    def test_a_booking_written_as_prose_still_renders(self) -> None:
        """`booking: "call them on the day"` used to end the render with an AttributeError."""
        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        plan["days"][0]["variants"]["balanced"]["items"][0]["booking"] = "call Casa Kyoto on the day"
        (self.dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        self.assertIn("call Casa Kyoto on the day", self._render())

    def test_a_party_that_is_not_a_list_is_not_counted(self) -> None:
        for wrong in (2, "2 adults and a child"):
            with self.subTest(party=wrong):
                tripfix.build(self.root)
                request = json.loads((self.dir / "request.json").read_text(encoding="utf-8"))
                request["party"] = wrong
                (self.dir / "request.json").write_text(json.dumps(request), encoding="utf-8")
                html = self._render()
                self.assertIn("party not recorded", html, "no count is better than a wrong one")
                self.assertNotIn("20 travellers", html, "a string's length is not a party size")

    def test_the_page_carries_the_gate_s_verdict_when_it_refuses(self) -> None:
        from tripdesk import workspace

        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        del plan["days"][0]["variants"]["chill"]
        (self.dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        self.assertFalse(workspace.check(SLUG)["ok"], "the gate refuses this workspace")
        html = self._render()
        self.assertIn("does not pass its own gate", html)
        self.assertIn("no chill variant", html)
        rendered = json.loads((self.dir / "render.json").read_text(encoding="utf-8"))
        self.assertFalse(rendered["check_ok"])
        self.assertTrue(rendered["check_errors"])

    def test_a_cost_with_no_currency_is_labelled(self) -> None:
        plan = json.loads((self.dir / "plan.json").read_text(encoding="utf-8"))
        plan["days"][0]["variants"]["balanced"]["items"][0]["cost"] = {"amount": 58, "as_of": "2026-10-15"}
        (self.dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        self.assertIn("(no currency recorded)", self._render())

    def test_a_future_dated_category_is_not_also_reported_as_an_age(self) -> None:
        from tripdesk import workspace

        profile_path = self.dir / "profile.json"
        payload = json.loads(profile_path.read_text(encoding="utf-8"))
        for item in payload["categories"].values():
            item["retrieved_at"] = "2027-06-01T00:00:00+00:00"
        profile_path.write_text(json.dumps(payload), encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("dated in the future" in e for e in errors), errors)
        self.assertFalse([e for e in errors if "None days" in e], errors)


class DayCardFactsTests(unittest.TestCase):
    """The card is what is carried to a venue with no signal (`references/output-format.md` §3)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        self.plan_path = self.root / "data" / "trips" / SLUG / "plan.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _cards(self) -> list[str]:
        from render_trip_artifact import render

        render(SLUG, edition="full", _approval_verified=True)
        html = (self.root / "data" / "trips" / SLUG / "trip.html").read_text(encoding="utf-8")
        return re.findall(r'<section class="daycard"[^>]*>(.*?)</section>', html, re.S)

    def test_every_day_card_carries_the_emergency_numbers_without_blank_form_noise(self) -> None:
        cards = self._cards()
        self.assertTrue(cards)
        for card in cards:
            with self.subTest(card=card[:40]):
                self.assertIn("Emergency numbers", card)
                self.assertNotIn("booking reference ____", card)

    def test_coordinates_are_printed_only_when_the_plan_really_has_them(self) -> None:
        for card in self._cards():
            self.assertNotIn("35.0116", card, "nothing in the plan carries coordinates")
        plan = json.loads(self.plan_path.read_text(encoding="utf-8"))
        plan["days"][0]["variants"]["balanced"]["items"][0]["coordinates"] = {"lat": 35.0116, "lon": 135.7681}
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.assertIn("35.0116, 135.7681", self._cards()[0])


class ProseFormattingTests(unittest.TestCase):
    def test_long_prose_is_bounded_without_losing_words(self) -> None:
        from render_trip_artifact import _prose_blocks

        text = (
            "Ten lanes were worked on today: flights and lodging were read live; "
            "rail and pass products came from the operator; entry and money came "
            "from the ministry; and venues came from their own pages. "
            "This is a bounded sweep, not the whole internet."
        )
        blocks = _prose_blocks(text, limit=90)
        self.assertGreater(len(blocks), 3)
        self.assertEqual(" ".join(blocks), text)
        self.assertLessEqual(max(map(len, blocks)), 90)
        self.assertTrue(any(block.startswith("This is a bounded sweep") for block in blocks))

    def test_common_abbreviations_do_not_become_sentence_breaks(self) -> None:
        from render_trip_artifact import _prose_blocks

        text = "The source is in the U.S. Entry rules are separate."
        self.assertEqual(_prose_blocks(text), [text])

    def test_an_unpunctuated_sentence_is_still_bounded(self) -> None:
        from render_trip_artifact import _prose_blocks

        text = " ".join(["word"] * 90)
        blocks = _prose_blocks(text, limit=80)
        self.assertGreater(len(blocks), 3)
        self.assertLessEqual(max(map(len, blocks)), 80)
        self.assertEqual(" ".join(blocks), text)

    def test_a_label_appears_once_across_continued_blocks(self) -> None:
        from render_trip_artifact import _labeled_prose_html

        rendered = _labeled_prose_html("Best for", " ".join(["word"] * 90), "meta")
        self.assertEqual(rendered.count("<b>Best for</b>"), 1)
        self.assertGreater(rendered.count("<p "), 1)

    def test_mobile_evidence_becomes_cards_without_losing_full_claims(self) -> None:
        from render_trip_artifact import CSS

        self.assertIn(".table-wrap table.responsive-table{min-width:0}", CSS)
        self.assertIn(".evidence-table .prose-block", CSS)
        self.assertIn("table:not(.responsive-table)", CSS)

    def test_print_turns_dense_option_tables_into_cards(self) -> None:
        from render_trip_artifact import CSS

        self.assertIn(".options-table td::before", CSS)
        self.assertIn(".stay-table td::before", CSS)
        self.assertIn("grid-template-columns:120px minmax(0,1fr)", CSS)

    def test_print_activity_index_flows_after_the_city_cards(self) -> None:
        from render_trip_artifact import PRINT_OVERRIDES

        self.assertIn(
            ".print-activity-gallery{display:block;page-break-before:auto;break-before:auto}",
            PRINT_OVERRIDES,
        )
        self.assertNotIn(
            ".print-activity-gallery{display:block;page-break-before:always;break-before:page}",
            PRINT_OVERRIDES,
        )
        self.assertIn(
            ".print-activity-city{display:block;width:100%;margin:0 0 10px;"
            "page-break-inside:auto;break-inside:auto}",
            PRINT_OVERRIDES,
        )
        self.assertIn(".print-activity-city li{page-break-inside:avoid", PRINT_OVERRIDES)

    def test_print_keeps_booking_details_and_compact_alternatives(self) -> None:
        from render_trip_artifact import POCKET_OVERRIDES, PRINT_OVERRIDES

        self.assertIn(
            ".pace-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));"
            "gap:8px;page-break-before:auto;break-before:auto;margin-top:6px}",
            PRINT_OVERRIDES,
        )
        self.assertIn(".pace-card h3{page-break-after:avoid;break-after:avoid}", PRINT_OVERRIDES)
        self.assertIn(
            ".pace-card{margin:5px 0;padding:7px 9px;font-size:8.5pt;line-height:1.2;"
            "page-break-inside:avoid;break-inside:avoid}",
            PRINT_OVERRIDES,
        )
        self.assertNotIn(".pace-card .alternative-list{display:none}", PRINT_OVERRIDES)
        self.assertIn(
            "body.pocket .daycard .booking-facts{font-size:8pt;"
            "break-inside:avoid;page-break-inside:avoid}",
            POCKET_OVERRIDES,
        )
        self.assertIn(
            "body.pocket .daycard .alternative-list{display:block;font-size:8pt;"
            "padding:6px 8px;margin-top:4px;"
            "break-inside:avoid;page-break-inside:avoid}",
            POCKET_OVERRIDES,
        )
        self.assertIn(
            "body.pocket .daycard .alternative-list .prose-block,\n  "
            "body.pocket .daycard .alternative-list .meta{display:none}",
            POCKET_OVERRIDES,
        )
        self.assertIn(
            "body.pocket .period-heading::after{content:\" · \" attr(data-context)",
            POCKET_OVERRIDES,
        )
        self.assertIn("body.pocket .pocket-nav{display:none}", POCKET_OVERRIDES)
        self.assertIn("body.pocket .day-swaps{display:block}", POCKET_OVERRIDES)
        self.assertIn(
            "body.pocket .pocket-pace-grid{display:grid;"
            "grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;"
            "margin-top:6px;break-inside:avoid;page-break-inside:avoid}",
            POCKET_OVERRIDES,
        )
        self.assertIn(
            "body.pocket .pocket-pace{break-inside:avoid;page-break-inside:avoid}",
            POCKET_OVERRIDES,
        )
        self.assertNotIn(
            "body.pocket .daycard .booking-facts,\n"
            "  body.pocket .daycard .alternative-list{display:none}",
            POCKET_OVERRIDES,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
