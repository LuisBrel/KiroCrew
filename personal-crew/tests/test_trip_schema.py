"""The checker: a complete plan passes, and every single hole is caught by name."""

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
SLUG = "kyoto-and-tokyo-2027-03"
sys.path.insert(0, str(APP / "skills" / "trip-planner" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import workspace  # noqa: E402


class SchemaTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def build(self) -> str:
        return tripfix.build(self.root)

    def check(self) -> dict:
        return workspace.check("kyoto-and-tokyo-2027-03")

    def assert_fails_with(self, needle: str) -> None:
        result = self.check()
        self.assertFalse(result["ok"], f"expected a failure mentioning {needle!r}; got {result['errors']}")
        self.assertTrue(
            any(needle in e for e in result["errors"]),
            f"no error mentioned {needle!r}; errors were {result['errors']}",
        )

    def test_a_complete_workspace_passes(self) -> None:
        self.build()
        result = self.check()
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["counts"]["days"], 4)
        self.assertEqual(result["counts"]["alternatives"], 2)
        self.assertIn("not that any fact is true", result["note"])
        self.assertTrue(any("blocked read" in w for w in result["warnings"]))

    def test_a_superseded_price_is_kept_without_a_false_freshness_warning(self) -> None:
        slug = self.build()
        path = self.root / "data" / "trips" / slug / "sources.jsonl"
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
        price = next(row for row in rows if row.get("price"))
        price["price"]["as_of"] = "2026-09-01T00:00:00+00:00"
        price["retrieved_at"] = "2026-09-01T00:00:00+00:00"
        path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
        result = self.check()
        self.assertTrue(any(str(price["id"]) in warning for warning in result["warnings"]), result)
        price["superseded_reason"] = "an earlier route; retained for audit"
        path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
        result = self.check()
        self.assertFalse(any(str(price["id"]) in warning for warning in result["warnings"]), result)
        self.assertGreaterEqual(result["counts"]["historical_evidence"], 1)

    def test_historical_unreferenced_evidence_does_not_pretend_to_be_current(self) -> None:
        slug = self.build()
        path = self.root / "data" / "trips" / slug / "sources.jsonl"
        historical = {
            "id": "src_9999",
            "claim": "superseded research retained for audit",
            "url": "https://example.org/old",
            "source": "example.org",
            "kind": "fetched",
            "trust": "not-applicable",
            "status": "read",
            "retrieved_at": "2026-09-01T00:00:00+00:00",
            "valid_from": None,
            "valid_to": None,
            "superseded_reason": "the current plan was rebuilt on newer route dates",
        }
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(historical) + "\n")
        result = self.check()
        self.assertFalse(any("src_9999" in warning for warning in result["warnings"]), result)
        self.assertEqual(result["counts"]["historical_evidence"], 1)

    def test_a_missing_intake_field_fails(self) -> None:
        slug = self.build()
        tripfix.drop_request_field(self.root, slug, "budget")
        self.assert_fails_with("request.json: budget is missing")

    def test_a_missing_profile_category_fails(self) -> None:
        slug = self.build()
        tripfix.drop_profile_category(self.root, slug, "entry")
        self.assert_fails_with("required category entry is missing")

    def test_a_stale_money_rule_fails(self) -> None:
        slug = self.build()
        tripfix.make_profile_stale(self.root, slug, "fx")
        self.assert_fails_with("profile: fx is past its bound")

    def test_a_day_without_all_three_variants_fails(self) -> None:
        slug = self.build()
        tripfix.drop_day_variant(self.root, slug, 0, "active")
        self.assert_fails_with("no active variant")

    def test_a_day_without_a_weather_alternate_fails(self) -> None:
        slug = self.build()
        tripfix.drop_weather_alternate(self.root, slug, 1)
        self.assert_fails_with("no weather alternate")

    def test_a_leg_without_a_zone_offset_fails(self) -> None:
        slug = self.build()
        tripfix.drop_leg_fields(self.root, slug, "tz_offset")
        self.assert_fails_with("no time zone offset")

    def test_a_leg_without_an_arrival_date_fails(self) -> None:
        slug = self.build()
        tripfix.drop_leg_fields(self.root, slug, "arrival_date")
        self.assert_fails_with("no arrival date")

    def test_a_budget_without_an_unknown_spend_line_fails(self) -> None:
        slug = self.build()
        tripfix.drop_unknown_spend(self.root, slug)
        self.assert_fails_with("unknown_spend")

    def test_a_budget_line_without_provenance_fails(self) -> None:
        slug = self.build()
        tripfix.unprovenance_a_budget_line(self.root, slug)
        self.assert_fails_with("needs evidence ids, or estimate: true with a basis")

    def test_a_budget_line_without_a_currency_fails(self) -> None:
        slug = self.build()
        tripfix.drop_budget_line_currency(self.root, slug)
        self.assert_fails_with("no currency")

    def test_a_shortlist_with_no_recorded_choice_fails(self) -> None:
        slug = self.build()
        tripfix.drop_chosen(self.root, slug)
        self.assert_fails_with("no chosen alternative is recorded")

    def test_a_chosen_alternative_with_no_reason_fails(self) -> None:
        slug = self.build()
        tripfix.blank_chosen_why(self.root, slug)
        self.assert_fails_with("says nothing about why")

    def test_an_item_pointing_at_a_missing_evidence_id_fails(self) -> None:
        slug = self.build()
        tripfix.break_item_evidence(self.root, slug)
        self.assert_fails_with("src_9999 does not exist")

    def test_an_option_price_without_terms_fails(self) -> None:
        slug = self.build()
        tripfix.drop_option_total_terms(self.root, slug)
        self.assert_fails_with("price is missing terms")

    def test_a_price_without_a_date_fails(self) -> None:
        slug = self.build()
        tripfix.undate_a_price(self.root, slug)
        self.assert_fails_with("price is missing as_of")

    def test_the_checker_names_the_slug_and_counts(self) -> None:
        self.build()
        result = self.check()
        self.assertEqual(result["slug"], "kyoto-and-tokyo-2027-03")
        self.assertGreaterEqual(result["counts"]["evidence"], 4)


class BudgetMoneyTests(unittest.TestCase):
    """The plan's own headline number was the one money figure the gate never checked."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)
        self.plan_path = self.root / "data" / "trips" / SLUG / "plan.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _mutate(self, fn) -> None:
        payload = json.loads(self.plan_path.read_text(encoding="utf-8"))
        fn(payload["budget"])
        self.plan_path.write_text(json.dumps(payload), encoding="utf-8")

    def test_the_total_must_be_an_object_with_an_amount_and_a_currency(self) -> None:
        self._mutate(lambda budget: budget.__setitem__("total", "about 2900, mostly quoted"))
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("budget total must be an object" in e for e in errors), errors)
        self._mutate(lambda budget: budget.__setitem__("total", {"amount": 2900}))
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("budget total is missing currency" in e for e in errors), errors)

    def test_a_budget_line_needs_a_number(self) -> None:
        self._mutate(lambda budget: budget["lines"].append(
            {"category": "contingency", "currency": "EUR", "estimate": True, "basis": "10% band"}))
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("no amount" in e for e in errors), errors)

    def test_a_line_in_another_currency_cannot_sit_inside_the_total(self) -> None:
        self._mutate(lambda budget: budget["lines"].append(
            {"category": "souvenir", "currency": "JPY", "amount": 500, "estimate": True, "basis": "a guess"}))
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("inside a EUR total" in e for e in errors), errors)


class ShapeFuzzTests(unittest.TestCase):
    """A workspace file is hand-edited, so a wrong type is the normal way it goes wrong.

    A mutation sweep over a passing workspace — every node, each replaced by a wrong-typed
    value — produced 1,849 Python tracebacks and 182 cases where `check` said ok and `render`
    raised. This is a bounded version of that sweep: it must stay at zero.
    """

    WRONG = [["x"], "text", 7, True, None, [], {}]

    def _nodes(self, value, path=()) -> list[tuple[tuple, object]]:
        out = []
        if isinstance(value, dict):
            for key, item in value.items():
                out.append((path, key))
                out.extend(self._nodes(item, path + (key,)))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                out.append((path, index))
                out.extend(self._nodes(item, path + (index,)))
        return out

    def _get(self, doc, path):
        for step in path:
            doc = doc[step]
        return doc

    def test_no_wrong_typed_value_makes_the_gate_or_the_renderer_raise(self) -> None:
        from render_trip_artifact import RenderError, render

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("request.json", "skeleton.json", "options.json"):
                tripfix.build(root)
                tripped = root / "data" / "trips" / SLUG / name
                original = json.loads(tripped.read_text(encoding="utf-8"))
                for path, key in self._nodes(original)[:5]:
                    for wrong in self.WRONG:
                        with self.subTest(file=name, path=path, key=key, wrong=wrong):
                            tripfix.build(root)
                            doc = json.loads(tripped.read_text(encoding="utf-8"))
                            self._get(doc, path)[key] = wrong
                            tripped.write_text(json.dumps(doc), encoding="utf-8")
                            checked = workspace.check(SLUG)          # must not raise
                            try:
                                render(SLUG, edition="full", _approval_verified=True)
                            except RenderError:
                                pass                                  # a named refusal is allowed
                            except Exception as exc:                   # noqa: BLE001
                                self.fail(f"render raised {type(exc).__name__} on {name} {path}[{key}]={wrong!r}")
                            self.assertIsInstance(checked["ok"], bool)


class WrongTypeFileTests(unittest.TestCase):
    """A file that exists but cannot be read is named, never a stack trace."""

    def test_an_unreadable_workspace_file_is_named_by_the_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            target = root / "data" / "trips" / SLUG / "plan.json"
            target.chmod(0o000)
            env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
            try:
                result = subprocess.run([sys.executable, "-B", str(CLI), "check", SLUG],
                                        capture_output=True, text=True, env=env, cwd=str(APP))
            finally:
                target.chmod(0o644)
            self.assertNotIn("Traceback", result.stderr, result.stderr)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            errors = json.loads(result.stdout)["errors"]
            self.assertTrue(any("plan.json is present but not readable" in e for e in errors), errors)

    def test_a_wrong_typed_file_is_named_as_corrupt_not_missing(self) -> None:
        for name, stat in (("skeleton.json", "a skeleton"), ("options.json", "a shortlist"),
                           ("plan.json", "a plan"), ("request.json", "an intake")):
            with self.subTest(name=name):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    tripfix.build(root)
                    (root / "data" / "trips" / SLUG / name).write_text("[]", encoding="utf-8")
                    errors = workspace.check(SLUG)["errors"]
                    self.assertTrue(any(f"{name} is present but not readable as {stat}" in e for e in errors),
                                    errors)
                    self.assertFalse(any(f"{name} is missing" in e for e in errors), errors)

    def test_a_nan_in_a_workspace_file_is_named_as_corrupt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            (root / "data" / "trips" / SLUG / "profile.json").write_text('{"categories": NaN}',
                                                                        encoding="utf-8")
            errors = workspace.check(SLUG)["errors"]
            self.assertTrue(any("profile.json is present but not readable" in e for e in errors), errors)


class DateFieldTests(unittest.TestCase):
    """Presence is not a date, and a `date_kind` nobody knows skips the date rule."""

    def _mutate(self, root: Path, fn) -> dict:
        path = root / "data" / "trips" / SLUG / "request.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        fn(payload)
        path.write_text(json.dumps(payload), encoding="utf-8")
        return workspace.check(SLUG)

    def test_a_date_that_is_not_a_date_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            result = self._mutate(root, lambda req: req.update({"date_start": "2026-13-45",
                                                                "date_end": "2027-13-99"}))
            self.assertFalse(result["ok"])
            self.assertTrue(any("date_start must be an ISO date" in e for e in result["errors"]),
                            result["errors"])

    def test_a_date_kind_nobody_knows_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)

            def strip_dates(req):
                req["date_kind"] = "someday"
                for key in ("date_start", "date_end", "window_earliest", "window_latest"):
                    req.pop(key, None)

            result = self._mutate(root, strip_dates)
            self.assertFalse(result["ok"], "a trip with no dates must not pass the gate")
            self.assertTrue(any("date_kind must be fixed or window" in e for e in result["errors"]),
                            result["errors"])


class TotalAmountTests(unittest.TestCase):
    def test_the_budget_total_amount_must_be_a_number(self) -> None:
        for wrong in ("about 2900, mostly quoted", True):
            with self.subTest(amount=wrong):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    tripfix.build(root)
                    path = root / "data" / "trips" / SLUG / "plan.json"
                    payload = json.loads(path.read_text(encoding="utf-8"))
                    payload["budget"]["total"]["amount"] = wrong
                    path.write_text(json.dumps(payload), encoding="utf-8")
                    errors = workspace.check(SLUG)["errors"]
                    self.assertTrue(any("budget total amount must be a number" in e for e in errors), errors)
    """A hand-edited workspace file of the wrong type is a named refusal, not a traceback."""

    def test_a_workspace_file_that_is_a_list_does_not_crash_the_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tripfix.build(root)
            for name in ("profile.json", "skeleton.json", "options.json", "plan.json", "request.json"):
                with self.subTest(name=name):
                    tripfix.build(root)
                    (root / "data" / "trips" / SLUG / name).write_text('["not", "an", "object"]', encoding="utf-8")
                    env = {**os.environ, "TRIPDESK_DATA_DIR": str(root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
                    checked = subprocess.run(
                        [sys.executable, "-B", str(CLI), "check", SLUG],
                        capture_output=True, text=True, env=env, cwd=str(APP),
                    )
                    self.assertNotIn("Traceback", checked.stderr, f"{name}: {checked.stderr}")
                    self.assertEqual(checked.returncode, 1, checked.stdout + checked.stderr)
                    self.assertFalse(json.loads(checked.stdout)["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
