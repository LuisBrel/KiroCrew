"""Owner-only HTML finance dashboard and local artifact publisher."""

from __future__ import annotations

import json
import stat
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "household-finance" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from financebook import artifact, core  # noqa: E402


def sample_analysis(*, injection: bool = False) -> dict:
    return {
        "schema": 2,
        "generated_at": "2026-10-24T12:00:00Z",
        "currency": "EUR",
        "ledger_updated_at": "2026-10-24T11:59:00Z",
        "source_freshness": {
            "latest_import_at": "2026-10-24T11:59:00Z",
            "latest_document_at": "2026-10-24T11:58:00Z",
            "latest_bill_period_end": "2026-09-30",
        },
        "summary": {
            "recorded_usage_kwh": 987.654,
            "recorded_expenses": 4321.99,
            "remaining_debt": 2345.67,
        },
        "latest_bill": {
            "amount": 4321.99,
            "currency": "EUR",
            "period_start": "2026-09-01",
            "period_end": "2026-09-30",
            "usage_kwh": 321.5,
            "source": "<script>alert('private')</script>" if injection else "Pepe Energy API",
        },
        "bill_history": [
            {"period_end": "2026-08-31", "amount": 2000.25, "usage_kwh": 200},
            {"period_end": "2026-09-30", "amount": 4321.99, "usage_kwh": 321.5},
        ],
        "why_latest_bill_is_high": ["A deterministic charge-line explanation."],
        "consumption": {
            "intervals": 36,
            "total_kwh": 987.654 if injection is False else 999.0,
            "hourly_available": False,
            "peak_hours": ["20", "19"],
            "months": [
                {"month": "2026-08", "kwh": 401.2, "cost": None},
                {"month": "2026-09", "kwh": 586.45, "cost": None},
            ],
            "days": [],
            "absence_periods": [
                {
                    "label": "Away",
                    "start": "2026-08-01T00:00:00+02:00",
                    "end": "2026-08-08T00:00:00+02:00",
                    "kwh": None,
                    "coverage": "missing",
                    "coverage_percent": 0.0,
                }
            ],
            "protection_off_periods": [
                {
                    "kind": "breakers-off",
                    "start": "2026-08-01T00:00:00+02:00",
                    "end": "2026-08-02T00:00:00+02:00",
                    "kwh": 2.0,
                    "coverage": "partial",
                    "coverage_percent": 50.0,
                }
            ],
        },
        "hourly_profiles": [
            {
                "from": "2026-01-01",
                "to": "2026-09-30",
                "hourly_average": [float(hour) for hour in range(24)],
            }
        ],
        "payments": {
            "by_currency": [
                {"currency": "EUR", "outstanding": 3456.78, "paid": 100.0, "billed": 3556.78}
            ],
            "overdue": [],
            "upcoming": [
                {
                    "bill_id": "bill-1",
                    "due_date": "2026-11-15",
                    "status": "upcoming",
                    "amount": 100,
                    "outstanding": 100,
                    "currency": "EUR",
                }
            ],
            "blocked": [],
        },
        "provider_messages": {
            "count": 1,
            "items": [
                {
                    "date": "2026-10-20",
                    "kind": "response",
                    "reference": "claim-abc",
                    "response": "Provider response summary.",
                    "source": "local extraction",
                }
            ],
        },
        "service_terms": {
            "coverage": "complete",
            "current": [
                {
                    "provider_id": "pepe",
                    "tariff": "Owner tariff",
                    "contracted_power_p1_kw": 4.6,
                    "contracted_power_p2_kw": 4.6,
                    "meter_serial": "M-SYNTHETIC",
                    "effective_from": "2025-07-01",
                    "billing_frequency": "monthly",
                }
            ],
        },
        "obligations": {
            "next_90_days": [
                {"due_date": "2026-11-01", "name": "Plan", "amount": 50, "installment": 1}
            ]
        },
        "budgets": [
            {
                "category": "food",
                "budget": 300,
                "spent": 250,
                "remaining": 50,
                "over_budget": False,
            }
        ],
        "anomalies": [
            {"kind": "usage_spike", "date": "2026-09-01", "note": "Test anomaly."}
        ],
        "savings_candidates": [
            {
                "name": "Plan review",
                "monthly_equivalent": 18,
                "why": "Compare terms before changing anything.",
            }
        ],
        "unresolved": [
            {
                "label": "<img src=x onerror=alert(1)>" if injection else "Meter read",
                "evidence_needed": "Actual reading.",
            }
        ],
        "action_queue": [
            {"id": "review", "label": "Review locally", "status": "READ ONLY"},
            {
                "id": "pay",
                "label": "Pay bill",
                "status": "OWNER APPROVAL REQUIRED",
                "risk": "payment",
            },
            {"id": "blocked", "label": "Missing terms", "status": "BLOCKED"},
        ],
        "high_risk_actions": [
            {
                "id": "payment",
                "label": "Pay a bill",
                "reason": "Separate exact approval required.",
                "write_enabled": False,
            }
        ],
    }


class FinanceArtifactTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "finance"
        core.init_ledger(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_rendered_dashboard_is_mobile_accessible_and_self_contained(self) -> None:
        rendered = artifact.render_html(sample_analysis(), version=3)
        self.assertIn('name="viewport"', rendered)
        self.assertIn("<main>", rendered)
        self.assertIn('role="img"', rendered)
        self.assertIn("<table>", rendered)
        self.assertIn("<caption>", rendered)
        self.assertIn("READ ONLY", rendered)
        self.assertIn("OWNER APPROVAL REQUIRED", rendered)
        self.assertIn("BLOCKED", rendered)
        self.assertIn("Upcoming, overdue or unresolved bill payments", rendered)
        self.assertIn("Provider messages and claim history", rendered)
        self.assertIn("Provider response summary.", rendered)
        self.assertIn("Unavailable is not zero", rendered)
        self.assertIn("Version v3", rendered)
        self.assertNotIn("<script", rendered.lower())
        self.assertNotIn("http://", rendered.lower())
        self.assertNotIn("https://", rendered.lower())
        self.assertNotIn('src="http', rendered.lower())
        self.assertIn("script-src 'none'", rendered)

    def test_prompt_injection_is_escaped(self) -> None:
        rendered = artifact.render_html(sample_analysis(injection=True), version=1)
        self.assertNotIn("<script>alert", rendered)
        self.assertNotIn("<img src=x", rendered)
        self.assertIn("&lt;script&gt;alert", rendered)
        self.assertIn("&lt;img src=x", rendered)

    def test_version_increments_only_for_changed_content(self) -> None:
        first = artifact.write_artifact(
            self.root,
            sample_analysis(),
            analysis_id="analysis-1",
        )
        repeat = artifact.write_artifact(
            self.root,
            sample_analysis(),
            analysis_id="analysis-2",
        )
        changed = artifact.write_artifact(
            self.root,
            sample_analysis(injection=True),
            analysis_id="analysis-3",
        )
        self.assertEqual((first["version"], repeat["version"], changed["version"]), (1, 1, 2))
        self.assertFalse(repeat["changed"])
        self.assertTrue(changed["changed"])
        state = json.loads(
            (
                self.root / "artifacts" / "dashboard" / "state.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(state["version"], 2)
        self.assertEqual(len(state["history"]), 2)
        self.assertEqual(
            state["history"][-1]["analysis_id"],
            "analysis-3",
        )

    def test_dashboard_files_are_private_and_receipt_has_no_values(self) -> None:
        receipt = artifact.write_artifact(
            self.root,
            sample_analysis(),
            analysis_id="analysis-safe",
        )
        rendered = json.dumps(receipt)
        for value in ("4321.99", "2345.67", "3456.78", "987.654"):
            self.assertNotIn(value, rendered)
        dashboard = self.root / "artifacts" / "dashboard"
        self.assertEqual(stat.S_IMODE(dashboard.stat().st_mode), 0o700)
        html_path = dashboard / "personal-finance-overview.html"
        state_path = dashboard / "state.json"
        self.assertEqual(stat.S_IMODE(html_path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(state_path.stat().st_mode), 0o600)

    def test_artifact_lock_is_private(self) -> None:
        with core.artifact_lock(self.root):
            pass
        lock = self.root / "artifacts" / ".lock"
        self.assertTrue(lock.is_file())
        self.assertEqual(stat.S_IMODE(lock.stat().st_mode), 0o600)

    def test_publisher_creates_then_updates_only_the_stable_slug(self) -> None:
        artifact.write_artifact(
            self.root,
            sample_analysis(),
            analysis_id="analysis-1",
        )
        calls = []
        published_state = {"exists": False, "version": 0}

        def runner(argv, **kwargs):
            calls.append((argv, kwargs))
            if "show" in argv:
                if "--meta" not in argv:
                    return subprocess.CompletedProcess(
                        argv,
                        0,
                        (
                            self.root
                            / "artifacts"
                            / "dashboard"
                            / "personal-finance-overview.html"
                        ).read_text(encoding="utf-8"),
                        "",
                    )
                if not published_state["exists"]:
                    return subprocess.CompletedProcess(argv, 1, "", "not found")
                return subprocess.CompletedProcess(
                    argv,
                    0,
                    json.dumps(
                        {
                            "slug": artifact.SLUG,
                            "kind": "html",
                            "version": published_state["version"],
                            "sharing": None,
                            "publication": None,
                        }
                    ),
                    "",
                )
            if "save" in argv or "update" in argv:
                published_state["exists"] = True
                published_state["version"] += 1
            return subprocess.CompletedProcess(argv, 0, f"version=1 {artifact.SLUG}", "")

        created = artifact.publish(self.root, runner=runner)
        self.assertEqual(created["action"], "created")
        save = next(argv for argv, _ in calls if "save" in argv)
        self.assertIn(artifact.SLUG, save)
        self.assertIn("--content-file", save)
        self.assertNotIn("--public", save)

        artifact.write_artifact(
            self.root,
            sample_analysis(injection=True),
            analysis_id="analysis-2",
        )
        calls.clear()
        updated = artifact.publish(self.root, runner=runner)
        self.assertEqual(updated["action"], "updated")
        update = next(argv for argv, _ in calls if "update" in argv)
        self.assertIn(artifact.SLUG, update)
        self.assertNotIn("delete", update)

    def test_publisher_refuses_shared_or_wrong_kind_artifact_before_write(self) -> None:
        artifact.write_artifact(
            self.root,
            sample_analysis(),
            analysis_id="analysis-1",
        )
        for metadata in (
            {
                "slug": artifact.SLUG,
                "kind": "html",
                "version": 2,
                "sharing": "PUBLIC",
            },
            {
                "slug": artifact.SLUG,
                "kind": "markdown",
                "version": 2,
                "sharing": None,
            },
        ):
            calls = []

            def runner(argv, **kwargs):
                calls.append(argv)
                return subprocess.CompletedProcess(
                    argv, 0, json.dumps(metadata), ""
                )

            with self.subTest(metadata=metadata):
                with self.assertRaises(artifact.ArtifactError):
                    artifact.publish(self.root, runner=runner)
                self.assertFalse(any("update" in argv for argv in calls))

    def test_publisher_requires_a_new_remote_version_after_update(self) -> None:
        artifact.write_artifact(
            self.root,
            sample_analysis(),
            analysis_id="analysis-1",
        )

        def runner(argv, **kwargs):
            if "show" in argv:
                return subprocess.CompletedProcess(
                    argv,
                    0,
                    json.dumps(
                        {
                            "slug": artifact.SLUG,
                            "kind": "html",
                            "version": 4,
                            "sharing": None,
                            "publication": None,
                        }
                    ),
                    "",
                )
            return subprocess.CompletedProcess(argv, 0, "updated", "")

        with self.assertRaisesRegex(artifact.ArtifactError, "did not record"):
            artifact.publish(self.root, runner=runner)


if __name__ == "__main__":
    unittest.main()
