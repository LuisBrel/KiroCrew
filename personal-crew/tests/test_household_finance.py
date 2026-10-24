"""Private household finance, energy analysis and dispute packet tests."""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

APP = Path(__file__).resolve().parents[1]
SKILL = APP / "skills" / "household-finance"
SCRIPTS = SKILL / "scripts"
CLI = SCRIPTS / "finance.py"
AGENT = APP / "agents" / "finance-analyst.json"
CONDUCTOR = APP / "agents" / "personal-crew-conductor.json"
sys.path.insert(0, str(SCRIPTS))

import local_explainer
from financebook import core, energy


class FinanceBase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "finance"
        core.init_ledger(self.root, "EUR")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write_json(self, name: str, value) -> Path:
        path = Path(self._tmp.name) / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def bundle(self) -> dict:
        return {
            "schema": 1,
            "currency": "EUR",
            "providers": [
                {
                    "id": "pepe",
                    "name": "Pepe Energy",
                    "kind": "electricity",
                    "account_ref": "masked:4721",
                },
            ],
            "bills": [
                {
                    "id": "pepe-2027-01",
                    "provider_id": "pepe",
                    "period_start": "2027-01-01",
                    "period_end": "2027-01-31",
                    "issue_date": "2027-02-02",
                    "amount": 80,
                    "usage_kwh": 150,
                    "line_items": [
                        {"label": "Power capacity", "amount": 20},
                        {"label": "Energy", "amount": 40},
                        {"label": "Taxes", "amount": 20},
                    ],
                },
                {
                    "id": "pepe-2027-02",
                    "provider_id": "pepe",
                    "period_start": "2027-02-01",
                    "period_end": "2027-02-28",
                    "issue_date": "2027-03-02",
                    "amount": 85,
                    "usage_kwh": 160,
                    "line_items": [
                        {"label": "Power capacity", "amount": 20},
                        {"label": "Energy", "amount": 44},
                        {"label": "Taxes", "amount": 21},
                    ],
                },
                {
                    "id": "pepe-2027-03",
                    "provider_id": "pepe",
                    "period_start": "2027-03-01",
                    "period_end": "2027-03-31",
                    "issue_date": "2027-04-02",
                    "amount": 140,
                    "usage_kwh": 260,
                    "line_items": [
                        {"label": "Power capacity", "amount": 24},
                        {"label": "Energy", "amount": 86},
                        {"label": "Taxes", "amount": 30},
                    ],
                },
            ],
            "usage": [
                {
                    "id": "usage-1",
                    "provider_id": "pepe",
                    "start": "2027-03-01T00:00:00+01:00",
                    "end": "2027-03-01T01:00:00+01:00",
                    "kwh": 1,
                    "cost": 0.25,
                },
                {
                    "id": "usage-2",
                    "provider_id": "pepe",
                    "start": "2027-03-01T01:00:00+01:00",
                    "end": "2027-03-01T02:00:00+01:00",
                    "kwh": 2,
                    "cost": 0.50,
                },
                {
                    "id": "usage-away",
                    "provider_id": "pepe",
                    "start": "2027-03-10T00:00:00+01:00",
                    "end": "2027-03-11T00:00:00+01:00",
                    "kwh": 0.4,
                    "cost": 0.10,
                },
            ],
            "absences": [
                {
                    "id": "away-march",
                    "label": "Away for seven days",
                    "start": "2027-03-10T00:00:00+01:00",
                    "end": "2027-03-17T00:00:00+01:00",
                },
            ],
            "expenses": [
                {
                    "id": "food-1",
                    "date": "2027-03-05",
                    "category": "food",
                    "amount": 120,
                    "description": "Groceries",
                },
                {
                    "id": "rent-1",
                    "date": "2027-03-01",
                    "category": "rent",
                    "amount": 900,
                    "description": "Rent",
                },
            ],
            "recurring": [
                {
                    "id": "phone",
                    "name": "Mobile plan",
                    "category": "phone",
                    "amount": 18,
                    "cadence": "monthly",
                    "next_due": "2027-03-15",
                },
            ],
            "obligations": [
                {
                    "id": "laptop",
                    "name": "Laptop plan",
                    "kind": "instalment_plan",
                    "remaining_principal": 640,
                    "installment_amount": 80,
                    "annual_rate_percent": 0,
                    "next_due": "2027-03-28",
                    "remaining_installments": 8,
                    "cadence": "monthly",
                    "payment_plan": "eight monthly payments",
                    "status": "active",
                },
            ],
            "budgets": [
                {
                    "id": "food-budget",
                    "category": "food",
                    "period_start": "2027-03-01",
                    "period_end": "2027-03-31",
                    "amount": 100,
                },
            ],
        }

    def import_bundle(self, value=None) -> dict:
        path = self.write_json("bundle.json", value or self.bundle())
        return core.import_bundle(self.root, path)


class StorageAndImportTests(FinanceBase):
    def test_ledger_and_artifacts_are_private(self) -> None:
        ledger = core.ledger_path(self.root)
        self.assertTrue(ledger.is_file())
        self.assertEqual(stat.S_IMODE(ledger.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.root.stat().st_mode), 0o700)

    def test_bundle_import_upserts_and_records_hash(self) -> None:
        first = self.import_bundle()
        self.assertTrue(first["ok"])
        self.assertEqual(first["counts"]["bills"]["added"], 3)
        value = self.bundle()
        value["bills"][0]["amount"] = 81
        second = self.import_bundle(value)
        self.assertEqual(second["counts"]["bills"]["replaced"], 3)
        ledger = core.load_ledger(self.root)
        self.assertEqual(
            next(row for row in ledger["bills"] if row["id"] == "pepe-2027-01")[
                "amount"
            ],
            81,
        )
        self.assertEqual(len(ledger["imports"]), 2)
        self.assertEqual(len(ledger["providers"]), 1)

    def test_credentials_ibans_and_card_numbers_are_refused(self) -> None:
        for patch in (
            {"password": "secret"},
            {
                "providers": [
                    {
                        "id": "pepe",
                        "name": "Pepe",
                        "kind": "electricity",
                        "account_ref": "ES9121000418450200051332",
                    }
                ]
            },
            {
                "expenses": [
                    {
                        "id": "food",
                        "date": "2027-03-01",
                        "category": "food",
                        "amount": 1,
                        "description": "4111 1111 1111 1111",
                    }
                ]
            },
            {
                "providers": [
                    {
                        "id": "pepe",
                        "name": "Pepe",
                        "kind": "electricity",
                        "account_ref": "ES91 2100 0418 4502 0005 1332",
                    }
                ]
            },
            {
                "meter_readings": [
                    {
                        "id": "meter",
                        "provider_id": "pepe",
                        "meter_serial": "ES91 2100 0418 4502 0005 1332",
                        "at": "2027-03-01T12:00:00+01:00",
                        "reading_kwh": 1000,
                    }
                ]
            },
        ):
            with self.subTest(patch=patch):
                value = self.bundle()
                value.update(patch)
                with self.assertRaises(core.FinanceError):
                    self.import_bundle(value)

    def test_csv_accepts_spanish_bill_dates_and_decimal_comma(self) -> None:
        self.import_bundle(
            {
                "providers": [
                    {"id": "pepe", "name": "Pepe Energy", "kind": "electricity"}
                ]
            }
        )
        csv_path = Path(self._tmp.name) / "bills.csv"
        csv_path.write_text(
            "id,provider_id,period_start,period_end,amount,usage_kwh,base_charge,energy_charge,taxes\n"
            'bill-apr,pepe,01/04/2027,30/04/2027,"100,50",190,"20,00","55,00","25,50"\n',
            encoding="utf-8",
        )
        result = core.import_csv(self.root, csv_path, kind="bills", provider_id="pepe")
        self.assertEqual(result["counts"]["bills"]["added"], 1)
        bill = core.load_ledger(self.root)["bills"][0]
        self.assertEqual(bill["amount"], 100.5)
        self.assertEqual(bill["period_start"], "2027-04-01")
        self.assertEqual(sum(item["amount"] for item in bill["line_items"]), 100.5)

    def test_malformed_or_unknown_fields_are_refused(self) -> None:
        value = self.bundle()
        value["typo"] = True
        with self.assertRaisesRegex(core.FinanceError, "unknown field"):
            self.import_bundle(value)
        value = self.bundle()
        value["usage"][0]["end"] = value["usage"][0]["start"]
        with self.assertRaisesRegex(core.FinanceError, "after"):
            self.import_bundle(value)

    def test_daily_usage_without_end_is_stored_without_inventing_hourly_detail(
        self,
    ) -> None:
        value = {
            "providers": [{"id": "pepe", "name": "Pepe Energy", "kind": "electricity"}],
            "usage": [
                {
                    "id": "daily-1",
                    "provider_id": "pepe",
                    "start": "2027-03-10",
                    "kwh": 3,
                },
            ],
        }
        path = self.write_json("daily.json", value)
        core.import_bundle(self.root, path)
        result = core.analyze(
            core.load_ledger(self.root),
            as_of=datetime(2027, 4, 30, 12, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(result["consumption"]["total_kwh"], 3)
        self.assertFalse(result["consumption"]["hourly_available"])
        self.assertEqual(result["consumption"]["peak_hours"], [])

    def test_concurrent_imports_do_not_lose_updates(self) -> None:
        paths = []
        for index in (1, 2):
            paths.append(
                self.write_json(
                    f"concurrent-{index}.json",
                    {
                        "providers": [
                            {
                                "id": f"provider-{index}",
                                "name": f"Provider {index}",
                                "kind": "other",
                            }
                        ],
                        "expenses": [
                            {
                                "id": f"expense-{index}",
                                "date": "2027-03-01",
                                "category": "other",
                                "amount": index,
                                "description": f"Expense {index}",
                            }
                        ],
                    },
                )
            )
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(
                pool.map(lambda path: core.import_bundle(self.root, path), paths)
            )
        self.assertTrue(all(result["ok"] for result in results))
        ledger = core.load_ledger(self.root)
        self.assertEqual(
            {row["id"] for row in ledger["expenses"]}, {"expense-1", "expense-2"}
        )

    def test_bill_document_is_private_and_hashed(self) -> None:
        self.import_bundle(
            {
                "providers": [
                    {"id": "pepe", "name": "Pepe Energy", "kind": "electricity"}
                ]
            }
        )
        source = Path(self._tmp.name) / "invoice.pdf"
        source.write_bytes(b"%PDF-1.4\nprivate synthetic invoice\n%%EOF\n")
        result = core.attach_document(
            self.root,
            source,
            label="March electricity invoice",
            kind="bill",
            provider_id="pepe",
            period_start="2027-03-01",
            period_end="2027-03-31",
            confirm_sensitive=True,
        )
        stored = self.root / "documents" / Path(result["stored_as"]).name
        self.assertTrue(stored.is_file())
        self.assertEqual(stat.S_IMODE(stored.stat().st_mode), 0o600)
        ledger = core.load_ledger(self.root)
        self.assertEqual(len(ledger["documents"]), 1)
        self.assertEqual(ledger["documents"][0]["sha256"], result["document"]["sha256"])

    def test_raw_document_requires_explicit_sensitive_confirmation(self) -> None:
        self.import_bundle(
            {
                "providers": [
                    {"id": "pepe", "name": "Pepe Energy", "kind": "electricity"}
                ]
            }
        )
        source = Path(self._tmp.name) / "invoice.pdf"
        source.write_bytes(b"%PDF-1.4\nsynthetic\n%%EOF\n")
        with self.assertRaisesRegex(core.FinanceError, "confirm-sensitive"):
            core.attach_document(
                self.root,
                source,
                label="March electricity invoice",
                kind="bill",
                provider_id="pepe",
            )
        self.assertFalse((self.root / "documents").exists())


class AnalysisTests(FinanceBase):
    def setUp(self) -> None:
        super().setUp()
        self.import_bundle()
        self.ledger = core.load_ledger(self.root)
        self.result = core.analyze(
            self.ledger,
            as_of=datetime(2027, 4, 30, 12, 0, tzinfo=timezone.utc),
        )

    def test_latest_bill_and_drivers_are_reconstructed(self) -> None:
        self.assertEqual(self.result["latest_bill"]["id"], "pepe-2027-03")
        self.assertEqual(self.result["bill_baseline"]["bills_used"], 2)
        self.assertGreater(self.result["bill_deltas"]["amount"], 50)
        self.assertTrue(
            any(
                "Power capacity" in line
                for line in self.result["why_latest_bill_is_high"]
            )
        )

    def test_local_calendar_day_is_preserved_across_utc_boundary(self) -> None:
        value = {
            "providers": [{"id": "pepe", "name": "Pepe", "kind": "electricity"}],
            "usage": [
                {
                    "id": "local-midnight",
                    "provider_id": "pepe",
                    "start": "2027-03-01T00:00:00+01:00",
                    "end": "2027-03-01T01:00:00+01:00",
                    "kwh": 1,
                }
            ],
        }
        core.import_bundle(self.root, self.write_json("timezone.json", value))
        result = core.analyze(
            core.load_ledger(self.root),
            as_of=datetime(2027, 4, 30, 12, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(result["consumption"]["days"][0]["date"], "2027-03-01")

    def test_multiday_usage_is_split_across_local_days_and_months(self) -> None:
        value = {
            "providers": [{"id": "pepe", "name": "Pepe", "kind": "electricity"}],
            "usage": [
                {
                    "id": "two-days",
                    "provider_id": "pepe",
                    "start": "2027-03-31T00:00:00+02:00",
                    "end": "2027-04-02T00:00:00+02:00",
                    "kwh": 4,
                    "cost": 1,
                    "resolution": "interval",
                }
            ],
        }
        core.import_bundle(self.root, self.write_json("multiday.json", value))
        consumption = core.analyze(
            core.load_ledger(self.root),
            as_of=datetime(2027, 4, 30, 12, 0, tzinfo=timezone.utc),
        )["consumption"]
        by_day = {row["date"]: row["kwh"] for row in consumption["days"]}
        by_month = {row["month"]: row["kwh"] for row in consumption["months"]}
        self.assertEqual(by_day["2027-03-31"], 2.0)
        self.assertEqual(by_day["2027-04-01"], 2.0)
        self.assertEqual(by_month["2027-03"], 5.4)
        self.assertEqual(by_month["2027-04"], 2.0)

    def test_as_of_excludes_future_observations(self) -> None:
        historical = core.analyze(
            self.ledger,
            as_of=datetime(2027, 3, 30, 12, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(historical["latest_bill"]["id"], "pepe-2027-02")

    def test_paid_off_active_obligation_has_no_installment(self) -> None:
        value = {
            "obligations": [
                {
                    "id": "paid-off",
                    "name": "Finished plan",
                    "kind": "instalment_plan",
                    "remaining_principal": 0,
                    "installment_amount": 80,
                    "remaining_installments": 0,
                    "next_due": "2027-03-28",
                    "cadence": "monthly",
                    "status": "active",
                }
            ]
        }
        core.import_bundle(self.root, self.write_json("paid-off.json", value))
        result = core.analyze(
            core.load_ledger(self.root),
            as_of=datetime(2027, 3, 30, 12, 0, tzinfo=timezone.utc),
        )
        self.assertFalse(
            any(
                row["id"] == "paid-off" for row in result["obligations"]["next_90_days"]
            )
        )

    def test_daily_hourly_and_absence_usage_are_calculated(self) -> None:
        consumption = self.result["consumption"]
        self.assertEqual(consumption["intervals"], 3)
        self.assertAlmostEqual(consumption["total_kwh"], 3.4)
        self.assertEqual(
            consumption["peak_hours"][0],
            "01"
            if consumption["hourly_kwh"]["01"] >= consumption["hourly_kwh"]["00"]
            else "00",
        )
        self.assertAlmostEqual(consumption["absence_periods"][0]["kwh"], 0.4)
        self.assertTrue(
            any(
                row["kind"] == "usage_during_reported_absence"
                for row in consumption["anomalies"]
            )
        )

    def test_instalments_recurring_and_budget_are_reported(self) -> None:
        obligations = self.result["obligations"]
        self.assertEqual(obligations["remaining_principal"], 640)
        self.assertGreaterEqual(len(obligations["next_90_days"]), 3)
        self.assertEqual(self.result["recurring"]["monthly_equivalent_total"], 18)
        self.assertTrue(self.result["budgets"][0]["over_budget"])

    def test_a_falling_meter_reading_is_flagged(self) -> None:
        extra = {
            "currency": "EUR",
            "meter_readings": [
                {
                    "id": "meter-1",
                    "provider_id": "pepe",
                    "cups": "ES0031405738001001JF0F",
                    "meter_serial": "M-1",
                    "at": "2027-03-01T10:00:00+01:00",
                    "reading_kwh": 200,
                },
                {
                    "id": "meter-2",
                    "provider_id": "pepe",
                    "cups": "ES0031405738001001JF0F",
                    "meter_serial": "M-1",
                    "at": "2027-03-02T10:00:00+01:00",
                    "reading_kwh": 199,
                },
            ],
        }
        path = self.write_json("meters.json", extra)
        core.import_bundle(self.root, path)
        result = core.analyze(
            core.load_ledger(self.root),
            as_of=datetime(2027, 4, 30, 12, 0, tzinfo=timezone.utc),
        )
        self.assertTrue(
            any(row["kind"] == "meter_reading_decrease" for row in result["anomalies"])
        )

    def test_artifact_is_versioned_and_markdown_is_readable(self) -> None:
        first = core.write_analysis(self.root, self.result)
        second = core.write_analysis(self.root, self.result)
        self.assertNotEqual(first["artifact_id"], second["artifact_id"])
        json_path = self.root / "artifacts" / Path(first["json"]).name
        md_path = self.root / "artifacts" / Path(first["markdown"]).name
        self.assertTrue(json_path.is_file())
        self.assertTrue(md_path.is_file())
        self.assertEqual(stat.S_IMODE(json_path.stat().st_mode), 0o600)
        text = md_path.read_text(encoding="utf-8")
        for phrase in (
            "Latest bill",
            "Consumption patterns",
            "Savings candidates",
            "No utility account was accessed",
        ):
            self.assertIn(phrase, text)
        index = (
            (self.root / "artifacts" / "index.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        )
        self.assertEqual(len(index), 2)


class EnergyDisputeTests(FinanceBase):
    def setUp(self) -> None:
        super().setUp()
        self.import_bundle()

    def test_dispute_packet_contains_exact_questions_and_is_not_sent(self) -> None:
        packet = self.write_json(
            "dispute.json",
            {
                "provider": "Pepe Energy",
                "distributor": "e-distribución",
                "cups": "ES0021000012345678AB",
                "bill_id": "pepe-2027-03",
                "issue_summary": "Saltan los plomos y hay consumo con la instalación desconectada.",
                "facts": [
                    "La potencia se aumentó pero los plomos siguen saltando.",
                    "Durante una ausencia de siete días se registraron 2–3 kWh diarios.",
                ],
                "observations": [
                    {
                        "at": "2027-03-10T00:00:00+01:00",
                        "kwh": 3,
                        "note": "Consumo con los plomos abajo.",
                        "evidence": "photo-001",
                    },
                ],
                "disputed_amount": 42.5,
                "currency": "EUR",
                "inspection_charge_quote": 60,
            },
        )
        result = energy.create_dispute(
            self.root,
            source=packet,
            as_of=datetime(2027, 3, 30, 12, 0, tzinfo=timezone.utc),
        )
        self.assertFalse(result["sent"])
        self.assertFalse(result["legal_advice"])
        text = (self.root / "disputes" / Path(result["markdown"]).name).read_text(
            encoding="utf-8"
        )
        for phrase in (
            "Reclamación formal",
            "ES0021000012345678AB",
            "importe exacto y desglosado",
            "No autorizo ningún cargo adicional",
            "curva de consumo",
            "Draft prepared",
        ):
            self.assertIn(phrase, text)

    def test_derived_dispute_finds_absence_consumption(self) -> None:
        result = energy.create_dispute(
            self.root,
            as_of=datetime(2027, 4, 30, 12, 0, tzinfo=timezone.utc),
        )
        text = (self.root / "disputes" / Path(result["markdown"]).name).read_text(
            encoding="utf-8"
        )
        self.assertIn("Away for seven days", text)
        self.assertIn("0.4 kWh", text)


class PackageBoundaryTests(unittest.TestCase):
    def test_skill_front_matter_and_links_resolve(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: household-finance\n"))
        self.assertIn("description: >-", text)
        for target in re.findall(r"\]\(([^)#\s]+)", text):
            if target.startswith(("http://", "https://")):
                continue
            self.assertTrue((SKILL / target).resolve().exists(), target)

    def test_agent_is_pinned_to_the_advertised_local_model(self) -> None:
        agent = json.loads(AGENT.read_text(encoding="utf-8"))
        conductor = json.loads(CONDUCTOR.read_text(encoding="utf-8"))
        self.assertEqual(agent["model"], "qwen::qwen3.8-27b-solstice-oq4e")
        self.assertIn("Never fall back to DeepSeek", agent["prompt"])
        self.assertIn("No Pepe Energy or other account scan", agent["prompt"])
        self.assertEqual(agent["mcpServers"], {})
        self.assertIn("finance.py review-local", conductor["prompt"])
        self.assertIn("Never read data/finance", conductor["prompt"])
        self.assertIn("never use spawn_run", conductor["prompt"])

    def test_setup_declares_finance_folder_and_archive(self) -> None:
        folders = json.loads(
            (APP / "setup" / "session-folders.json").read_text(encoding="utf-8")
        )["folders"]
        by_path = {row["path"]: row for row in folders}
        self.assertEqual(
            by_path["Personal/finance-analyst"]["default_agent"],
            "finance-analyst",
        )
        self.assertIn("Personal/Archive/Assistant runs", by_path)

    def test_cli_has_no_network_client(self) -> None:
        text = "\n".join(
            path.read_text(encoding="utf-8")
            for path in (SCRIPTS / "financebook").glob("*.py")
        )
        for forbidden in (
            "import requests",
            "urllib.request",
            "http.client",
            "socket.socket",
        ):
            self.assertNotIn(forbidden, text)

    def test_local_review_is_fixed_to_loopback_and_returns_no_values(self) -> None:
        self.assertEqual(local_explainer.REQUESTED_MODEL, "qwen3.8-27b-solstice-oq4e")
        self.assertEqual(local_explainer.SERVED_MODEL, "solstice-27b-oQ4e")
        self.assertEqual(local_explainer.MODEL_ENDPOINT, "http://127.0.0.1:8095")
        self.assertEqual(local_explainer.SUPERVISOR_ENDPOINT, "http://127.0.0.1:8199")
        self.assertIsNone(
            local_explainer._NoRedirect().redirect_request(
                None, None, 302, "Found", {}, "https://example.org/leak"
            )
        )
        self.assertEqual(
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(CLI),
                    "review-local",
                    "--help",
                ],
                capture_output=True,
                text=True,
                check=False,
            ).returncode,
            0,
        )

    def test_local_review_writes_private_artifact_without_sensitive_stdout(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "finance"
            core.init_ledger(root, "EUR")
            bundle = FinanceBase.bundle(self)
            bundle["bills"][-1]["amount"] = 987.65
            bundle_path = Path(tmp) / "local-review.json"
            bundle_path.write_text(json.dumps(bundle), encoding="utf-8")
            core.import_bundle(root, str(bundle_path))
            with (
                mock.patch.object(
                    local_explainer,
                    "_ensure_model",
                    return_value="solstice-27b-oQ4e",
                ),
                mock.patch.object(
                    local_explainer,
                    "_request_json",
                    return_value={
                        "model": "solstice-27b-oQ4e",
                        "choices": [
                            {
                                "message": {
                                    "content": "## Bottom line\n\nLocal review ready."
                                }
                            }
                        ],
                    },
                ),
            ):
                receipt = local_explainer.review(
                    root,
                    as_of=datetime(2027, 4, 30, 12, 0, tzinfo=timezone.utc),
                )
            rendered = json.dumps(receipt)
            self.assertNotIn("987.65", rendered)
            self.assertNotIn("Pepe Energy", rendered)
            self.assertEqual(receipt["requested_model"], "qwen3.8-27b-solstice-oq4e")
            artifact = (
                core.data_root(root) / "artifacts" / Path(receipt["artifact"]).name
            )
            self.assertTrue(artifact.is_file())
            self.assertEqual(stat.S_IMODE(artifact.stat().st_mode), 0o600)
            self.assertIn("Local review ready.", artifact.read_text(encoding="utf-8"))

    def test_cli_smoke_init_import_analyze_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "finance"
            env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
            init = subprocess.run(
                [sys.executable, "-B", str(CLI), "--data-dir", str(root), "init"],
                capture_output=True,
                text=True,
                env=env,
                cwd=str(APP),
                check=False,
            )
            self.assertEqual(init.returncode, 0, init.stdout + init.stderr)
            bundle = Path(tmp) / "bundle.json"
            bundle.write_text(
                json.dumps(
                    {
                        "providers": [
                            {"id": "pepe", "name": "Pepe Energy", "kind": "electricity"}
                        ],
                        "bills": [
                            {
                                "id": "bill-1",
                                "provider_id": "pepe",
                                "period_start": "2027-03-01",
                                "period_end": "2027-03-31",
                                "amount": 90,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            imported = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(CLI),
                    "--data-dir",
                    str(root),
                    "import",
                    "--file",
                    str(bundle),
                ],
                capture_output=True,
                text=True,
                env=env,
                cwd=str(APP),
                check=False,
            )
            self.assertEqual(imported.returncode, 0, imported.stdout + imported.stderr)
            analyzed = subprocess.run(
                [sys.executable, "-B", str(CLI), "--data-dir", str(root), "analyze"],
                capture_output=True,
                text=True,
                env=env,
                cwd=str(APP),
                check=False,
            )
            self.assertEqual(analyzed.returncode, 0, analyzed.stdout + analyzed.stderr)
            status = subprocess.run(
                [sys.executable, "-B", str(CLI), "--data-dir", str(root), "status"],
                capture_output=True,
                text=True,
                env=env,
                cwd=str(APP),
                check=False,
            )
            self.assertEqual(status.returncode, 0, status.stdout + status.stderr)
            self.assertEqual(json.loads(status.stdout)["counts"]["bills"], 1)


if __name__ == "__main__":
    unittest.main()
