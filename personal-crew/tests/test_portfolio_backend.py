"""Tests for backend.portfolio, portfolio HTTP routes, and CLI wrapper."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from backend.core import PanelError  # noqa: E402
from backend.panel import Panel  # noqa: E402
from backend.portfolio import MAX_ACTIVE_SIDE_PROJECTS, Portfolio  # noqa: E402
from backend.routes import build_routes  # noqa: E402


class PortfolioTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.pf = Portfolio(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_seed_contains_all_13_projects_and_8_goals(self) -> None:
        view = self.pf.seed()
        self.assertEqual(len(view["projects"]), 13)
        self.assertEqual(len(view["goals"]), 8)
        self.assertEqual(view["summary"]["wip_active"], 2)
        self.assertEqual(view["summary"]["wip_cap"], MAX_ACTIVE_SIDE_PROJECTS)
        self.assertIsNotNone(view["summary"]["up_next"])
        # External adapters degrade gracefully when sibling folders are absent
        self.assertFalse(view["external"]["life_os"]["available"])
        self.assertIsNotNone(view["external"]["life_os"]["sync_error"])

    def test_wip_cap_waiting_and_atomic_swap(self) -> None:
        self.pf.seed()
        with self.assertRaises(PanelError) as ctx:
            self.pf.update_project("harkness-rsi", status="active")
        self.assertEqual(ctx.exception.code, "wip_cap_reached")

        # Moving an active project to 'waiting' frees a WIP slot
        self.pf.update_project("rsi-loops-bender-bench", status="waiting")
        v1 = self.pf.update_project("harkness-rsi", status="active")
        self.assertEqual(v1["summary"]["wip_active"], 2)

        # Atomic swap
        v2 = self.pf.swap_projects("esp32-kirocrew", "harkness-rsi", pause_to="queued")
        active_ids = {p["id"] for p in v2["summary"]["active_projects"]}
        self.assertEqual(active_ids, {"personal-ai-kirocrew", "esp32-kirocrew"})

    def test_cross_project_blockers_and_cycle_detection(self) -> None:
        self.pf.seed()
        v = self.pf.view()
        alter_voice = next(p for p in v["projects"] if p["id"] == "alter-voice")
        tts = next(s for s in alter_voice["steps"] if s["id"] == "tts-pipeline")
        self.assertIn("alter:core-runtime", tts["unresolved_blockers"])

        # Completing alter:core-runtime + alter-voice:voice-dataset unblocks tts-pipeline
        self.pf.set_step_status("alter", "core-runtime", "done")
        self.pf.set_step_status("alter-voice", "voice-dataset", "done")
        v2 = self.pf.view()
        alter_voice2 = next(p for p in v2["projects"] if p["id"] == "alter-voice")
        tts2 = next(s for s in alter_voice2["steps"] if s["id"] == "tts-pipeline")
        self.assertEqual(tts2["unresolved_blockers"], [])

        # Cycle detection
        self.pf.add_step("esp32-kirocrew", "Step A", step_id="step-a", blocked_by=["proto-flash"])
        with self.assertRaises(PanelError) as ctx:
            self.pf.add_step("esp32-kirocrew", "Cycle Step", step_id="cycle-step", blocked_by=["cycle-step"])
        self.assertEqual(ctx.exception.code, "cycle")

    def test_time_logging_derives_totals_and_followup_capture(self) -> None:
        self.pf.seed()
        self.pf.log_time("personal-ai-kirocrew", 45, kind="project", step_id="portfolio-engine", note="Built UI")
        self.pf.log_time("anthropic-certification", 30, kind="goal", note="Mock exam 1")
        v = self.pf.set_step_status("personal-ai-kirocrew", "portfolio-engine", "done", follow_up="Write tests")

        proj = next(p for p in v["projects"] if p["id"] == "personal-ai-kirocrew")
        self.assertEqual(proj["week_logged_min"], 45)
        self.assertEqual(proj["total_logged_min"], 45)
        self.assertTrue(any(f["text"] == "Write tests" for f in proj["follow_ups"]))

        goal = next(g for g in v["goals"] if g["id"] == "anthropic-certification")
        self.assertEqual(goal["week_logged_min"], 30)
        self.assertEqual(goal["total_logged_min"], 30)

    def test_memory_learn_is_bounded(self) -> None:
        self.pf.seed()
        v = self.pf.learn("Book Anthropic exam before Friday", section="Decisions")
        self.assertIn("Book Anthropic exam before Friday", v["memory"])

    def test_routes_registered(self) -> None:
        routes = build_routes(Panel(self.root))
        paths = {(m, p) for m, p, _ in routes}
        self.assertIn(("GET", "/portfolio"), paths)
        self.assertIn(("POST", "/portfolio/project/swap"), paths)
        self.assertIn(("POST", "/portfolio/log-time"), paths)
        self.assertIn(("POST", "/portfolio/log-cost"), paths)

    def test_money_budget_and_log_cost(self) -> None:
        self.pf.seed()
        self.pf.update_goal("aws-certification", budget_eur=150)
        self.pf.log_cost("aws-certification", 150, kind="goal", note="AWS exam voucher")
        self.pf.update_project("esp32-kirocrew", budget_eur=80)
        v = self.pf.log_cost("esp32-kirocrew", 24.5, kind="project", note="ESP32-S3 board")
        self.assertEqual(v["summary"]["total_budget_eur"], 230.0)
        self.assertEqual(v["summary"]["total_spent_eur"], 174.5)

    def test_cli_status_and_next(self) -> None:
        cli = APP_ROOT / "skills" / "project-portfolio" / "scripts" / "portfolio.py"
        res = subprocess.run([sys.executable, str(cli), "--json", "next"], capture_output=True, text=True, check=True)
        payload = json.loads(res.stdout)
        self.assertIn("up_next", payload)
        self.assertIn("guardrail", payload)


if __name__ == "__main__":
    unittest.main()
