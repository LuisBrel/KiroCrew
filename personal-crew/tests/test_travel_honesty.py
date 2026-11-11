"""Travel scan honesty gates and the reachable full-route comparison gate.

No browser and no network: finalise_rows is pure, and the init test runs the CLI
against a temporary TRIPDESK_DATA_DIR.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCAN = APP / "skills" / "trip-planner" / "scripts" / "travel_scan.py"
TRIP = APP / "skills" / "trip-planner" / "scripts" / "trip.py"
SKILL = APP / "skills" / "trip-planner" / "SKILL.md"
LIMITS = APP / "skills" / "trip-planner" / "scripts" / "tripdesk" / "limits.py"


def scan_module():
    spec = importlib.util.spec_from_file_location("travel_scan_honesty", SCAN)
    loaded = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(loaded)
    return loaded


SCAN_MOD = scan_module()


def row(site, rows, travellers="", blocked=False):
    return {"site": site, "rows": rows, "travellers": travellers, "blocked": blocked}


class PartyBasisTests(unittest.TestCase):
    def test_a_one_adult_fare_is_not_reported_as_the_party_total(self) -> None:
        rows = [row("google-flights", ["€210"], "taxes + fees for 1 adult")]
        ok, out, problem = SCAN_MOD.finalise_rows(rows, adults=2)
        self.assertFalse(ok)
        self.assertTrue(out[0]["blocked"])
        self.assertEqual(out[0]["stage"], "traveller_basis")
        self.assertIn("2 were requested", out[0]["reason"])
        self.assertEqual(problem, "")

    def test_the_matching_party_basis_passes(self) -> None:
        rows = [row("google-flights", ["€210"], "taxes + fees for 3 adults")]
        ok, out, _ = SCAN_MOD.finalise_rows(rows, adults=3)
        self.assertTrue(ok)
        self.assertFalse(out[0]["blocked"])

    def test_an_unreadable_basis_is_not_treated_as_wrong(self) -> None:
        rows = [row("google-flights", ["€210"], "")]
        ok, _out, _ = SCAN_MOD.finalise_rows(rows, adults=2)
        self.assertTrue(ok)

    def test_a_single_traveller_needs_no_read_back(self) -> None:
        rows = [row("google-flights", ["€210"], "taxes + fees for 1 adult")]
        ok, _out, _ = SCAN_MOD.finalise_rows(rows, adults=1)
        self.assertTrue(ok)


class LodgingBasisTests(unittest.TestCase):
    # Strings copied from the live pages on 2026-11-11.
    BOOKING = "2 adults · 0 children · 1 room Search Lisbon"
    AIRBNB = "Guests 2 guests Become a host filters"

    def test_booking_occupancy_matching_the_party_passes(self) -> None:
        rows = [dict(row("booking", ["hotel"]), occupancy=self.BOOKING)]
        ok, _out, _problem = SCAN_MOD.finalise_rows(rows, adults=2, rooms=1, children=0)
        self.assertTrue(ok)

    def test_booking_with_a_wrong_room_count_fails_the_row(self) -> None:
        rows = [dict(row("booking", ["hotel"]), occupancy=self.BOOKING)]
        ok, out, _problem = SCAN_MOD.finalise_rows(rows, adults=2, rooms=3, children=0)
        self.assertFalse(ok)
        self.assertEqual(out[0]["stage"], "traveller_basis")
        self.assertIn("1 room(s) vs 3 requested", out[0]["reason"])

    def test_airbnb_guest_count_matching_passes(self) -> None:
        rows = [dict(row("airbnb", ["home"]), occupancy=self.AIRBNB)]
        ok, _out, _problem = SCAN_MOD.finalise_rows(rows, adults=2)
        self.assertTrue(ok)

    def test_airbnb_with_a_wrong_guest_count_fails(self) -> None:
        rows = [dict(row("airbnb", ["home"]), occupancy=self.AIRBNB)]
        ok, out, _problem = SCAN_MOD.finalise_rows(rows, adults=4)
        self.assertFalse(ok)
        self.assertIn("2 guest(s) but 4 adult(s)", out[0]["reason"])

    def test_a_year_in_the_page_text_is_not_taken_as_a_guest_count(self) -> None:
        rows = [dict(row("airbnb", ["home"]), occupancy="2027 Guests 2027")]
        self.assertIsNone(SCAN_MOD._stated("2027 Guests", "guests?"))


class EmptyResultTests(unittest.TestCase):
    def test_a_page_with_no_rows_is_not_a_successful_read(self) -> None:
        rows = [row("google-flights", ["€210"], ""), row("booking", [], "")]
        ok, _out, problem = SCAN_MOD.finalise_rows(rows, adults=1)
        self.assertFalse(ok)
        self.assertEqual(problem, "no_results:booking")

    def test_a_blocked_page_is_not_counted_as_empty(self) -> None:
        rows = [row("booking", [], "", blocked=True)]
        ok, _out, problem = SCAN_MOD.finalise_rows(rows, adults=1)
        self.assertFalse(ok)  # blocked is still a failed run
        self.assertEqual(problem, "")

    def test_every_site_with_rows_passes(self) -> None:
        rows = [row("google-flights", ["€210"], ""), row("booking", ["hotel"], "")]
        ok, _out, problem = SCAN_MOD.finalise_rows(rows, adults=1)
        self.assertTrue(ok)
        self.assertEqual(problem, "")


class ScanParameterTests(unittest.TestCase):
    def _args(self, *extra):
        return SCAN_MOD.parser().parse_args(
            ["all", "--depart", "2027-03-01", "--checkin", "2027-03-01",
             "--checkout", "2027-03-08", "--dry-run", *extra])

    def test_currency_reaches_google_flights_and_booking(self) -> None:
        urls = dict(SCAN_MOD.build_urls(self._args("--currency", "USD")))
        self.assertIn("curr=USD", urls["google-flights"])
        self.assertIn("selected_currency=USD", urls["booking"])

    def test_the_airbnb_region_disambiguates_the_city(self) -> None:
        urls = dict(SCAN_MOD.build_urls(self._args("--region", "Ishikawa")))
        self.assertIn("Ishikawa", urls["airbnb"])

    def test_booking_children_and_property_type_are_threaded(self) -> None:
        urls = dict(SCAN_MOD.build_urls(
            self._args("--children", "2", "--property-type", "hostels")))
        self.assertIn("group_children=2", urls["booking"])
        self.assertIn("ht_id", urls["booking"])

    def test_a_robots_txt_mention_is_not_a_block(self) -> None:
        import re as _re
        for site, pattern in SCAN_MOD.BLOCKED.items():
            with self.subTest(site=site):
                self.assertIsNone(_re.search(pattern, "see our robots.txt policy", _re.I))

    def test_the_press_and_hold_wall_is_a_block_where_the_pack_says_so(self) -> None:
        import re as _re
        self.assertIsNotNone(_re.search(SCAN_MOD.BLOCKED["airbnb"], "Press and hold", _re.I))
        self.assertIsNotNone(_re.search(SCAN_MOD.BLOCKED["skyscanner"], "Access Denied", _re.I))

    def test_a_dry_run_reports_the_preflight_it_now_performs(self) -> None:
        with unittest.mock.patch.object(SCAN_MOD, "_preflight",
                                        return_value={"ok": False, "detail": "no ego"}):
            out = SCAN_MOD.scan(self._args())
        self.assertTrue(out["dry_run"])
        self.assertFalse(out["preflight"]["ok"])
        self.assertIn("warning", out)
        self.assertEqual(len(out["sites"]), 5)


class SiteIsolationTests(unittest.TestCase):
    def test_a_thrown_site_becomes_a_row_not_a_lost_run(self) -> None:
        script = SCAN_MOD.browser_script(
            "travel-scan", [("skyscanner", "https://example.test/a")], adults=1)
        self.assertIn("catch (err)", script)
        self.assertIn("const failedRow = { site, error:", script)
        self.assertIn("TRAVEL_ROW=", script)

    def test_an_error_row_fails_the_run_but_keeps_the_other_rows(self) -> None:
        rows = [row("skyscanner", [], ""), row("booking", ["hotel"], "")]
        rows[0]["error"] = "Timeout 30000ms exceeded"
        ok, out, problem = SCAN_MOD.finalise_rows(rows, adults=1)
        self.assertFalse(ok)
        self.assertEqual(problem, "site_error:skyscanner")
        self.assertEqual(out[0]["stage"], "site_error")
        self.assertEqual(out[1]["rows"], ["hotel"])
        self.assertFalse(out[1]["blocked"])


class TimeoutResilienceTests(unittest.TestCase):
    def _args(self):
        return SCAN_MOD.parser().parse_args(
            ["all", "--depart", "2027-03-01", "--checkin", "2027-03-01",
             "--checkout", "2027-03-08"])

    def test_streamed_rows_are_kept_newest_per_site(self) -> None:
        text = (
            'TRAVEL_ROW={"site": "booking", "rows": ["old"], "blocked": false}\n'
            'TRAVEL_ROW={"site": "booking", "rows": ["new"], "blocked": false}\n'
            'TRAVEL_ROW={"site": "airbnb", "error": "boom", "rows": []}\n'
            'noise line\n'
        )
        rows = {r["site"]: r for r in SCAN_MOD.parse_partial(text)}
        self.assertEqual(rows["booking"]["rows"], ["new"])
        self.assertEqual(rows["airbnb"]["error"], "boom")

    def test_a_killed_run_returns_the_sites_that_answered(self) -> None:
        streamed = ('TRAVEL_ROW={"site": "booking", "rows": ["hotel"], "blocked": false, '
                    '"occupancy": "2 adults"}\n')
        expired = unittest.mock.Mock(side_effect=__import__("subprocess").TimeoutExpired(
            ["ego"], 30, output=streamed.encode(), stderr=b""))
        with unittest.mock.patch.object(SCAN_MOD, "_preflight",
                                        return_value={"ok": True, "detail": ""}), \
                unittest.mock.patch.object(SCAN_MOD, "file_session",
                                           return_value={"attempted": False}), \
                unittest.mock.patch.object(SCAN_MOD.subprocess, "run", expired):
            out = SCAN_MOD.scan(self._args())
        self.assertFalse(out["ok"])
        self.assertEqual(out["stage"], "timeout")
        self.assertTrue(out["partial"])
        self.assertEqual([r["site"] for r in out["sites"]], ["booking"])
        self.assertIn("google-flights", out["failed_sites"])
        self.assertIn("booking", out["detail"])


class CurrencyLabelTests(unittest.TestCase):
    def test_every_row_carries_the_requested_currency_and_opodo_says_it_cannot(self) -> None:
        rows = [{"site": "google-flights", "rows": ["€1"], "blocked": False},
                {"site": "opodo", "rows": ["€1"], "blocked": False}]
        proc = unittest.mock.Mock(returncode=0, stdout=(
            "TRAVEL_SCAN_RESULTS=" + json.dumps(rows) + "\n"), stderr="")
        args = SCAN_MOD.parser().parse_args(
            ["all", "--depart", "2027-03-01", "--checkin", "2027-03-01",
             "--checkout", "2027-03-08", "--currency", "USD"])
        with unittest.mock.patch.object(SCAN_MOD, "_preflight",
                                        return_value={"ok": True, "detail": ""}), \
                unittest.mock.patch.object(SCAN_MOD, "file_session",
                                           return_value={"attempted": False}), \
                unittest.mock.patch.object(SCAN_MOD.subprocess, "run", return_value=proc):
            out = SCAN_MOD.scan(args)
        by_site = {r["site"]: r for r in out["sites"]}
        self.assertEqual(by_site["google-flights"]["currency"], "USD")
        self.assertNotIn("currency_note", by_site["google-flights"])
        self.assertIn("does not reach it", by_site["opodo"]["currency_note"])


class SingleDefinitionTests(unittest.TestCase):
    def test_the_renderer_uses_the_one_lane_definition(self) -> None:
        render = (APP / "skills" / "trip-planner" / "scripts" / "render_trip_artifact.py").read_text()
        self.assertIn("full_comparison.COVERAGE_CATEGORIES", render)
        self.assertNotIn('"Availability and booking":', render)

    def test_the_skill_lists_the_five_freshness_windows(self) -> None:
        skill = SKILL.read_text()
        for window in ("24 h", "72 h", "7 days", "14 days", "30 days"):
            with self.subTest(window=window):
                self.assertIn(window, skill)

    def test_the_plan_count_matches_the_gate(self) -> None:
        schema = (APP / "skills" / "trip-planner" / "references" / "state-schema.md").read_text()
        self.assertIn("the default is three complete plans", schema)
        self.assertIn("the gate accepts 3–4", schema)


class StageTokenParityTests(unittest.TestCase):
    def test_every_advance_token_is_documented_in_the_skill(self) -> None:
        spec = importlib.util.spec_from_file_location("trip_limits", LIMITS)
        limits = importlib.util.module_from_spec(spec)
        assert spec.loader
        spec.loader.exec_module(limits)
        skill = SKILL.read_text()
        for token in limits.STAGES:
            with self.subTest(token=token):
                self.assertIn("`%s`" % token, skill)


class ComparisonModeTests(unittest.TestCase):
    def test_init_can_seed_the_full_route_comparison_gate(self) -> None:
        request = {
            "slug": "honesty-trip",
            "departure": "BCN",
            "date_kind": "fixed",
            "date_start": "2027-03-01",
            "date_end": "2027-03-08",
            "party": [{"kind": "adult", "count": 2}],
            "budget": {"currency": "EUR", "basis": "total", "amount": 3000},
            "destination_kind": "city",
            "destination": "Lisbon",
            "route_shape": "single-base",
            "vibe": "food",
        }
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            src = data / "request.json"
            src.write_text(json.dumps(request))
            env = dict(os.environ, TRIPDESK_DATA_DIR=str(data / "data"))
            proc = subprocess.run(
                [sys.executable, str(TRIP), "init", "honesty-trip", "--file", str(src),
                 "--comparison-mode", "full_routes"],
                capture_output=True, text=True, env=env, timeout=120,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            written = json.loads((data / "data" / "trips" / "honesty-trip" / "request.json").read_text())
            self.assertEqual(written["comparison_mode"], "full_routes")
            sys.path.insert(0, str(APP / "skills" / "trip-planner" / "scripts"))
            try:
                from tripdesk import full_comparison as fc
            finally:
                sys.path.pop(0)
            self.assertTrue(fc.is_full({}, {}, written))


if __name__ == "__main__":
    unittest.main()
