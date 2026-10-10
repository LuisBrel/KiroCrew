"""Round 14 date-planner fixes (scan of 2026-10-02): plans past midnight, Gate 2, the state store.

Pure offline: plan.py is imported from its folder and every store lives in a temp dir.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "date-planner" / "scripts"


def load_plan():
    saved = {n: sys.modules.pop(n) for n in ("plan", "_shared", "_shared.source_verification") if n in sys.modules}
    sys.path.insert(0, str(SCRIPTS))
    try:
        return importlib.import_module("plan")
    finally:
        sys.path.remove(str(SCRIPTS))
        for n in ("plan", "_shared", "_shared.source_verification"):
            sys.modules.pop(n, None)
        sys.modules.update(saved)


PLAN = load_plan()


def stop(name, arrive, minutes, travel=10):
    return {"name": name, "arrive": arrive, "minutes": minutes, "travel_next": travel, "kind": "bar"}


def rules(plan, severity=None):
    return sorted({f.rule for f in PLAN.check_plan(plan) if severity is None or f.severity == severity})


class MidnightTests(unittest.TestCase):
    def base(self, stops, hard_end="01:30"):
        return {"slug": "late", "date": "2099-01-01", "city": "Madrid", "hard_end": hard_end, "stops": stops}

    def test_add_stop_files_an_after_midnight_stop_last(self) -> None:
        stops = [stop("Nightcap", "00:30", 30), stop("Dinner", "22:00", 75), stop("Late bar", "23:30", 40)]
        stops.sort(key=PLAN.evening_order)
        self.assertEqual([s["name"] for s in stops], ["Dinner", "Late bar", "Nightcap"])

    def test_a_plan_past_midnight_has_no_false_timing_errors(self) -> None:
        plan = self.base([stop("Dinner", "22:00", 75), stop("Late bar", "23:30", 45), stop("Nightcap", "00:45", 30)])
        self.assertNotIn("TIME001", rules(plan, "ERROR"))
        self.assertNotIn("TIME005", rules(plan, "ERROR"))

    def test_a_real_overlap_after_midnight_is_still_caught(self) -> None:
        plan = self.base([stop("Late bar", "23:30", 80), stop("Nightcap", "00:30", 30)])
        self.assertIn("TIME001", rules(plan, "ERROR"))

    def test_a_daytime_plan_is_unchanged(self) -> None:
        self.assertEqual(PLAN.wrap_past_midnight(20 * 60, 18 * 60), 20 * 60)
        self.assertEqual(PLAN.wrap_past_midnight(23 * 60, 10 * 60), 23 * 60)
        self.assertEqual(PLAN.wrap_past_midnight(45, 23 * 60 + 30), 45 + 1440)


class StoreTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name

    def store(self):
        return PLAN.Store(self.root)

    def test_root_defaults_to_the_skills_own_state_folder(self) -> None:
        args = PLAN.build_parser().parse_args(["init"])
        self.assertEqual(Path(args.root), (ROOT / "skills" / "date-planner" / "state").resolve())

    def test_a_corrupt_history_line_is_reported_and_its_id_is_not_reused(self) -> None:
        st = self.store()
        os.makedirs(self.root, exist_ok=True)
        path = st.path(PLAN.FILES["history"])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps({"id": "H1"}) + "\n{broken\n" + json.dumps({"id": "H2"}) + "\n")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rows = st.read("history")
            nxt = PLAN._next_history_number(st)
        self.assertEqual(len(rows), 2)
        self.assertIn("line 2 is not valid JSON", err.getvalue())
        self.assertEqual(nxt, 4)  # 3 lines on disk, highest id H2: never hand out H3 twice

    def partner(self, body, **kw):
        st = self.store()
        path = st.path(PLAN.PARTNER)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        args = argparse.Namespace(likes=kw.get("likes"), avoid=None, never=None, worked=kw.get("worked"))
        with mock.patch.object(st, "require"), contextlib.redirect_stdout(io.StringIO()):
            PLAN.cmd_partner_set(st, args)
        with open(path, encoding="utf-8") as fh:
            return fh.read()

    def test_partner_set_compares_whole_lines(self) -> None:
        body = self.partner("## Likes\n- wine bars\n", likes=["wine"])
        self.assertIn("- wine\n", body)
        self.assertIn("- wine bars\n", body)
        again = self.partner(body, likes=["wine"])
        self.assertEqual(again.count("- wine\n"), 1)

    def test_partner_set_adds_a_missing_what_worked_heading(self) -> None:
        body = self.partner("## Likes\n- jazz\n", worked="the rooftop")
        self.assertIn("## What worked\n", body)
        self.assertIn("the rooftop", body.split("## What worked", 1)[1])


class Gate2Tests(unittest.TestCase):
    def approve(self, findings, force):
        store = mock.Mock()
        store.load_plan.return_value = {"slug": "s", "stops": []}
        args = argparse.Namespace(slug="s", force=force, approved=False)
        err = io.StringIO()
        with mock.patch.object(PLAN, "check_plan", return_value=findings), contextlib.redirect_stderr(err):
            return PLAN.cmd_approve(store, args), err.getvalue()

    def test_force_never_overrides_verify001(self) -> None:
        f = PLAN.Finding("VERIFY001", "ERROR", "stop 1", "unverified")
        code, err = self.approve([f], force=True)
        self.assertEqual(code, 1)
        self.assertIn("VERIFY001", err)

    def test_force_still_passes_other_errors_to_the_gate4_check(self) -> None:
        f = PLAN.Finding("TIME001", "ERROR", "stop 1", "short")
        code, err = self.approve([f], force=True)
        self.assertEqual(code, 2)          # refused by Gate 4 (no --approved), not by the ERROR
        self.assertIn("Gate 4", err)
        self.assertNotIn("blocking finding", err)

    def test_the_check_hint_names_the_real_command(self) -> None:
        text = (SCRIPTS / "plan.py").read_text(encoding="utf-8")
        self.assertNotIn('"  --explain <RULE_ID>', text)
        PLAN.build_parser().parse_args(["explain", "TIME001"])


if __name__ == "__main__":
    unittest.main()
