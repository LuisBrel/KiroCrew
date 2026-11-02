"""`trip.py` as the skill actually calls it: a real process, real exit codes."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
CLI = APP / "skills" / "trip-planner" / "scripts" / "trip.py"
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-B", str(CLI), *args],
            capture_output=True,
            text=True,
            env=self.env,
            cwd=str(APP),
        )

    def write_request(self, slug: str, destination: str = "Portugal",
                      budget: dict | None = None) -> Path:
        path = self.root / f"{slug}-request.json"
        path.write_text(json.dumps({
            "slug": slug,
            "departure": "Barcelona",
            "date_kind": "fixed",
            "date_start": "2027-05-10",
            "date_end": "2027-05-17",
            "party": [{"label": "adult 1"}, {"label": "adult 2"}],
            "budget": budget or {
                "amount": 3200,
                "currency": "EUR",
                "basis": "per_person",
            },
            "destination_kind": "fixed",
            "destination": destination,
            "route_shape": "single_base",
            "vibe": "balanced",
        }), encoding="utf-8")
        return path

    def test_init_creates_a_workspace_and_reports_the_directory(self) -> None:
        request = self.write_request("trip-one")
        result = self.run_cli("init", "trip-one", "--country", "PT", "--file", str(request))
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(Path(payload["dir"]).is_dir())
        self.assertEqual(self.run_cli("status", "trip-one").returncode, 0)

    def test_init_refuses_an_incomplete_intake_without_creating_a_workspace(self) -> None:
        result = self.run_cli("init", "half-trip", "--destination", "Portugal")
        self.assertEqual(result.returncode, 2)
        payload = json.loads(result.stdout)
        self.assertIn("complete request file", payload["error"])
        self.assertIn("request.json: departure is missing", payload["errors"])
        self.assertFalse((self.root / "data" / "trips" / "half-trip").exists())

    def test_init_accepts_an_explicit_research_first_budget(self) -> None:
        request = self.write_request(
            "open-budget",
            budget={"currency": "EUR", "basis": "research_first"},
        )
        result = self.run_cli("init", "open-budget", "--file", str(request))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        written = json.loads(
            (self.root / "data" / "trips" / "open-budget" / "request.json")
            .read_text(encoding="utf-8")
        )
        self.assertEqual(written["budget"], {"currency": "EUR", "basis": "research_first"})

    def test_a_complete_fixture_passes_the_gate(self) -> None:
        tripfix.build(self.root)
        result = self.run_cli("check", SLUG)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["counts"]["days"], 4)

    def test_a_broken_workspace_fails_the_gate_with_a_named_reason(self) -> None:
        tripfix.build(self.root)
        tripfix.drop_weather_alternate(self.root, SLUG, 0)
        result = self.run_cli("check", SLUG)
        self.assertEqual(result.returncode, 1)
        payload = json.loads(result.stdout)
        self.assertFalse(payload["ok"])
        self.assertTrue(any("no weather alternate" in e for e in payload["errors"]))

    def test_sources_lists_every_url_and_marks_the_blocked_read(self) -> None:
        tripfix.build(self.root)
        result = self.run_cli("sources", SLUG)
        self.assertEqual(result.returncode, 0)
        payload = json.loads(result.stdout)
        self.assertGreaterEqual(payload["count"], 4)
        self.assertTrue(payload["blocked"])
        self.assertTrue(all(u.startswith("https://") for u in payload["urls"]))

    def test_passmath_refuses_an_undated_price_and_explains_why(self) -> None:
        tripfix.build(self.root)
        offers = self.root / "offers.json"
        offers.write_text(
            json.dumps(
                {
                    "legs": [
                        {"id": "l1", "from": "A", "to": "B", "price": {"amount": 100, "currency": "EUR", "as_of": "2026-10-15", "source": "rail"}}
                    ],
                    "offers": [{"name": "pass", "price": {"amount": 80, "currency": "EUR", "source": "rail"}, "covers": ["l1"]}],
                }
            ),
            encoding="utf-8",
        )
        result = self.run_cli("passmath", SLUG, "--offers", str(offers))
        self.assertEqual(result.returncode, 1)
        payload = json.loads(result.stdout)
        self.assertFalse(payload["ok"])
        self.assertIn("as_of", payload["error"])

    def test_passmath_gives_a_verdict_when_every_price_is_dated(self) -> None:
        tripfix.build(self.root)
        offers = self.root / "offers.json"
        offers.write_text(
            json.dumps(
                {
                    "legs": [
                        {"id": "l1", "from": "A", "to": "B", "price": {"amount": 120, "currency": "EUR", "as_of": "2026-10-15", "source": "rail"}},
                        {"id": "l2", "from": "B", "to": "C", "price": {"amount": 110, "currency": "EUR", "as_of": "2026-10-15", "source": "rail"}},
                    ],
                    "offers": [
                        {"name": "7-day pass", "price": {"amount": 200, "currency": "EUR", "as_of": "2026-10-15", "source": "rail"}, "covers": ["l1", "l2"]}
                    ],
                }
            ),
            encoding="utf-8",
        )
        result = self.run_cli("passmath", SLUG, "--offers", str(offers))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["verdict"], "pass wins")

    def test_rules_reports_a_gap_on_an_uncovered_date(self) -> None:
        tripfix.build(self.root)
        payload = self.root / "rules.json"
        payload.write_text(
            json.dumps(
                {
                    "dates": ["2026-12-31"],
                    "rules": {"xx.entry": [{"value": "new rule", "source": "authority", "valid_from": "2027-01-01", "valid_to": None}]},
                }
            ),
            encoding="utf-8",
        )
        result = self.run_cli("rules", SLUG, "--rules", str(payload))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["gaps"], {"xx.entry": ["2026-12-31"]})

    def test_export_copies_the_workspace_out(self) -> None:
        tripfix.build(self.root)
        target = self.root / "exported"
        result = self.run_cli("export", SLUG, "--to", str(target))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((target / SLUG / "plan.json").is_file())

    def test_an_unknown_category_is_a_usage_error_not_a_crash(self) -> None:
        tripfix.build(self.root)
        result = self.run_cli("profile", "set", SLUG, "--category", "nonsense", "--value", "x", "--source", "y")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown category", result.stderr)

    def test_init_refuses_to_replace_a_trip_already_under_way(self) -> None:
        first_request = self.write_request("trip-one")
        first = self.run_cli("init", "trip-one", "--country", "PT", "--file", str(first_request))
        self.assertEqual(first.returncode, 0, first.stderr)
        second_request = self.write_request("trip-one", destination="Somewhere else")
        again = self.run_cli("init", "trip-one", "--file", str(second_request))
        self.assertEqual(again.returncode, 2, again.stdout + again.stderr)
        self.assertIn("already exists", json.loads(again.stdout)["error"])
        request = json.loads((self.root / "data" / "trips" / "trip-one" / "request.json").read_text(encoding="utf-8"))
        self.assertEqual(request["destination"], "Portugal", "a refused init must change nothing")
        forced = self.run_cli("init", "trip-one", "--file", str(second_request), "--force")
        self.assertEqual(forced.returncode, 0, forced.stdout + forced.stderr)
        request = json.loads((self.root / "data" / "trips" / "trip-one" / "request.json").read_text(encoding="utf-8"))
        self.assertEqual(request["destination"], "Somewhere else")

    def test_force_really_starts_the_trip_over(self) -> None:
        """`--force` rewrote three files and left the plan, options and spine of the old trip."""
        tripfix.build(self.root)
        tripped = self.root / "data" / "trips" / SLUG
        new_request = self.root / "new-request.json"
        new_request.write_text(json.dumps({
            "slug": SLUG, "destination": "Portugal", "departure": "Barcelona",
            "date_kind": "fixed", "date_start": "2027-05-10", "date_end": "2027-05-17",
            "party": [{"label": "adult 1"}], "budget": {"amount": 1000, "currency": "EUR", "basis": "per_person"},
            "destination_kind": "fixed", "route_shape": "single_base", "vibe": "balanced",
        }), encoding="utf-8")
        result = self.run_cli("init", SLUG, "--force", "--file", str(new_request))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["started"])
        for name in ("plan.json", "options.json", "sources.jsonl"):
            with self.subTest(name=name):
                self.assertFalse((tripped / name).is_file(), f"{name} belonged to the previous trip")
        superseded = tripped / payload["superseded"].split("/")[-1]
        self.assertTrue(superseded.is_dir(), "nothing is deleted: the old trip is kept together")
        self.assertTrue((superseded / "plan.json").is_file())
        # And the new trip does not pass a gate it has not earned.
        self.assertEqual(self.run_cli("check", SLUG).returncode, 1)

    def test_a_corrupt_workspace_file_is_named_as_corrupt_not_missing(self) -> None:
        tripfix.build(self.root)
        (self.root / "data" / "trips" / SLUG / "profile.json").write_text("{ not json", encoding="utf-8")
        result = self.run_cli("check", SLUG)
        self.assertEqual(result.returncode, 1)
        errors = json.loads(result.stdout)["errors"]
        self.assertTrue(any("not readable as a destination profile" in e for e in errors), errors)
        self.assertFalse(any("profile.json is missing" in e for e in errors), errors)

    def test_passmath_with_no_offers_refuses_instead_of_ranking_nothing(self) -> None:
        tripfix.build(self.root)
        payload = self.root / "legs-only.json"
        payload.write_text(json.dumps({"legs": [], "offers": []}), encoding="utf-8")
        result = self.run_cli("passmath", SLUG, "--offers", str(payload))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("names no offers", json.loads(result.stdout)["error"])

    def test_rules_with_no_rules_refuses_instead_of_passing(self) -> None:
        tripfix.build(self.root)
        payload = self.root / "no-rules.json"
        payload.write_text(json.dumps({"rules": {}, "dates": ["2026-11-01"]}), encoding="utf-8")
        result = self.run_cli("rules", SLUG, "--rules", str(payload))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("names no rules", json.loads(result.stdout)["error"])

    def test_a_wrong_shaped_payload_refuses_before_writing_anything(self) -> None:
        tripfix.build(self.root)
        before = (self.root / "data" / "trips" / SLUG / "skeleton.json").read_text(encoding="utf-8")
        payload = self.root / "bad-skeleton.json"
        payload.write_text(json.dumps({"shape": "multi_city", "stops": ["Tokyo", "Kyoto"], "legs": []}),
                           encoding="utf-8")
        result = self.run_cli("skeleton", "set", SLUG, "--file", str(payload))
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("must be an object", json.loads(result.stdout)["error"])
        self.assertEqual((self.root / "data" / "trips" / SLUG / "skeleton.json").read_text(encoding="utf-8"),
                         before, "a refused payload is not written")
        # and the workspace still checks
        self.assertEqual(self.run_cli("check", SLUG).returncode, 0)

    def test_a_candidate_citing_an_id_that_does_not_exist_is_refused(self) -> None:
        tripfix.build(self.root)
        candidates = self.root / "bad-evidence.json"
        candidates.write_text(json.dumps({
            "nights": 4, "party": 2, "currency": "EUR",
            "candidates": [{"kind": "hotel", "name": "H", "basis": "per_stay",
                            "price": {"amount": 300, "currency": "EUR", "as_of": "2026-10-15"},
                            "evidence": ["src_9999"]}],
        }), encoding="utf-8")
        result = self.run_cli("stay", SLUG, "--candidates", str(candidates))
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("src_9999", json.loads(result.stdout)["error"])

    def test_a_command_for_a_trip_that_does_not_exist_refuses_and_leaves_nothing(self) -> None:
        commands = [
            ("status", "no-such-trip"),
            ("sources", "no-such-trip"),
            ("pricecards", "no-such-trip"),
            ("clock", "no-such-trip"),
            ("render", "no-such-trip"),
            ("profile", "show", "no-such-trip"),
            ("skeleton", "show", "no-such-trip"),
            ("export", "no-such-trip", "--to", str(self.root / "out")),
            ("record", "no-such-trip", "--claim", "a price", "--source", "a page"),
            ("advance", "no-such-trip", "--stage", "research"),
            ("fetch", "no-such-trip", "--what", "fx"),
            ("media", "no-such-trip", "--file", str(self.root / "x.png"), "--licence", "own-work",
             "--source-url", "https://example.org"),
        ]
        for command in commands:
            with self.subTest(command=command[0]):
                result = self.run_cli(*command)
                self.assertEqual(result.returncode, 2, f"{command}: {result.stdout}{result.stderr}")
                self.assertNotIn("Traceback", result.stderr, f"{command} crashed: {result.stderr}")
                self.assertFalse(json.loads(result.stdout)["ok"], command)
        self.assertFalse(
            (self.root / "data" / "trips" / "no-such-trip").exists(),
            "a refusal must not leave a phantom trip behind for the next command to trust",
        )

    def test_a_json_file_that_is_not_an_object_is_a_usage_error(self) -> None:
        tripfix.build(self.root)
        not_an_object = self.root / "array.json"
        not_an_object.write_text('["a", "list"]', encoding="utf-8")
        result = self.run_cli("stay", SLUG, "--candidates", str(not_an_object))
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("expected a JSON object", result.stderr)

    def test_nan_is_refused_at_the_door_and_never_printed(self) -> None:
        """`NaN` is what Python writes and no strict JSON reader accepts."""
        tripfix.build(self.root)
        refused = self.run_cli("record", SLUG, "--claim", "a fare", "--url", "https://e.org/a",
                               "--kind", "owner-read", "--price-amount", "nan",
                               "--price-currency", "EUR", "--price-as-of", "2026-10-15")
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertIn("finite", json.loads(refused.stdout)["error"])
        in_file = self.root / "nan.json"
        in_file.write_text('{"legs": [], "offers": [{"name": "p", "price": {"amount": NaN}}]}', encoding="utf-8")
        result = self.run_cli("passmath", SLUG, "--offers", str(in_file))
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("not a number JSON can carry", result.stderr)

    def test_a_read_date_nobody_can_parse_is_refused_not_becoming_infinity(self) -> None:
        tripfix.build(self.root)
        result = self.run_cli("profile", "set", SLUG, "--category", "currency", "--value", "Euro",
                              "--source", "a note", "--retrieved-at", "2027-01-05 (from the page)")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("ISO", json.loads(result.stdout)["error"])
        shown = self.run_cli("profile", "show", SLUG)
        self.assertEqual(shown.returncode, 0, shown.stdout + shown.stderr)
        self.assertNotIn("Infinity", shown.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
