"""Pepe Energy site pack and read-only extraction contracts."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
EGO = APP / "vendor-skills" / "ego-browser"
SITE_TOOLS = EGO / "tools" / "sites"
PACK = EGO / "references" / "sites" / "pepe-energy.md"
TIERS = json.loads((SITE_TOOLS / "tiers.json").read_text(encoding="utf-8"))

sys.path.insert(0, str(SITE_TOOLS))
import pepe_energy  # noqa: E402

sys.path.insert(0, str(APP / "skills" / "household-finance" / "scripts"))
from financebook import pepe  # noqa: E402
from financebook import core  # noqa: E402


def _module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class PepeSitePackTests(unittest.TestCase):
    def test_pack_is_registered_and_lints_clean(self) -> None:
        expected = TIERS["sites"]["pepe-energy"]
        self.assertEqual(
            set(expected),
            {
                "open-home",
                "account-home",
                "read-bills",
                "download-invoice",
                "read-consumption",
                "capture-api-baseline",
                "read-contract",
                "read-payments",
                "read-messages",
                "sign-in",
            },
        )
        lint = _module("pepe_site_lint", SITE_TOOLS / "lint_pack.py")
        self.assertEqual(lint.lint([PACK]), [])

    def test_pack_keeps_external_mutations_outside_the_read_workflow(self) -> None:
        text = PACK.read_text(encoding="utf-8")
        for phrase in (
            "read only",
            "Never type credentials",
            "must never be clicked",
            "fresh exact approval",
            "Never click a send, accept, claim or inspection control",
            "shadow-DOM",
        ):
            self.assertIn(phrase, text)
        self.assertNotRegex(
            text,
            r"(?i)(fill|type|insertText|paste)\s*\([^)]*(?:password|contrase)",
        )
        self.assertNotIn("console.log(await page.snapshot())", text)

    def test_page_states_are_classified_without_clicking(self) -> None:
        cases = {
            "login": ("Correo Contraseña", 1, ""),
            "captcha": ("Completa el CAPTCHA", 0, ""),
            "two-factor": ("Introduce el código de verificación", 0, ""),
            "empty": ("No tienes facturas todavía", 0, ""),
            "ready": ("Inicio Consumo Facturas", 0, ""),
            "changed-dom-or-unavailable": (
                "Cargando",
                0,
                "https://clientes.pepeenergy.com/v/e_123/facturas",
            ),
        }
        for expected, (text, fields, url) in cases.items():
            with self.subTest(expected=expected):
                self.assertEqual(
                    pepe_energy.classify_state(
                        text,
                        password_fields=fields,
                        url=url,
                    ),
                    expected,
                )

    def test_api_routes_are_normalized_and_limited_to_get_reads(self) -> None:
        entries = [
            "https://clientes.pepeenergy.com/api/v1.2/places/e_123/invoices/by_period?from=x",
            "https://clientes.pepeenergy.com/api/v1.2/contracts/electricity/999/consumption/months?from=x",
            "https://clientes.pepeenergy.com/api/v1.2/contracts/electricity/999/payments",
            "https://example.org/api/v1.2/places/e_123/invoices/by_period",
        ]
        self.assertEqual(
            pepe_energy.select_api_routes(entries),
            [
                "/api/v1.2/contracts/electricity/<contract>/consumption/months",
                "/api/v1.2/places/<account>/invoices/by_period",
            ],
        )

    def test_failed_or_wrong_download_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "empty.pdf"
            empty.write_bytes(b"")
            wrong = Path(tmp) / "wrong.pdf"
            wrong.write_bytes(b"<html>not a pdf</html>")
            good = Path(tmp) / "good.pdf"
            good.write_bytes(b"%PDF-1.4\nsynthetic\n%%EOF\n")
            with self.assertRaises(pepe_energy.PepeSiteError):
                pepe_energy.validate_download(empty)
            with self.assertRaises(pepe_energy.PepeSiteError):
                pepe_energy.validate_download(wrong)
            result = pepe_energy.validate_download(good)
            self.assertEqual(result["kind"], "pdf")
            self.assertEqual(len(result["sha256"]), 64)

    def test_api_field_adapter_drops_identity_and_bank_fields(self) -> None:
        captured = {
            "/api/v1.2/contracts/electricity/999": {
                "body": {
                    "contract": {
                        "code": "private-contract",
                        "activation_date": "2025-07-01",
                        "power_p1_kw": 4.6,
                        "power_p2_kw": 4.6,
                        "access_tariff": {"name": "Synthetic tariff"},
                        "supply_point": {
                            "code": "ES0021000000000000AA",
                            "address": "Private address",
                        },
                        "bank": {"iban_code": "ES0000000000000000000000"},
                    },
                    "price_list_options": [
                        {
                            "current": True,
                            "friendly_name": "Synthetic product",
                            "code": "PRODUCT",
                        }
                    ],
                }
            },
            "/api/v1.2/places/e_x/invoices/by_period": {
                "body": {
                    "periods": [
                        {
                            "type": "electricity",
                            "invoices": [
                                {
                                    "type": "electricity",
                                    "code": "private-invoice",
                                    "invoice_date": "2026-09-01",
                                    "date_due": "2026-09-20",
                                    "period_start_date": "2026-08-01",
                                    "period_end_date": "2026-08-31",
                                    "total_amount": 80,
                                    "residual_amount": 0,
                                    "consumption_kwh": 100,
                                    "payment_state": "paid",
                                    "payment_url": "https://private.invalid/pay",
                                    "invoice_lines": [],
                                }
                            ]
                        },
                        {
                            "type": "gas",
                            "invoices": [
                                {
                                    "type": "gas",
                                    "code": "gas-invoice",
                                    "invoice_date": "2026-09-01",
                                    "date_due": "2026-09-20",
                                    "period_start_date": "2026-08-01",
                                    "period_end_date": "2026-08-31",
                                    "total_amount": 80,
                                    "residual_amount": 0,
                                    "consumption_kwh": 100,
                                    "payment_state": "paid",
                                    "invoice_lines": [],
                                }
                            ],
                        }
                    ]
                }
            },
            "/api/v1.2/contracts/electricity/999/consumption/months": {
                "body": {
                    "periods": [
                        {
                            "period": {"period_name": "Punta"},
                            "months": [
                                {
                                    "month": "2026-09",
                                    "value": {"consumption": 30},
                                }
                            ],
                        }
                    ]
                }
            },
            "/api/v1.2/contracts/electricity/999/consumption/heatmap": {
                "body": {
                    "from": "2026-01-01",
                    "to": "2026-09-30",
                    "consumptions_average": [[0] * 7 for _ in range(24)],
                }
            },
        }
        captured[
            "/api/v1.2/contracts/electricity/999/consumption/heatmap"
        ]["body"]["has_data"] = False
        bundle = pepe.build_bundle(captured)
        result = json.dumps(bundle)
        self.assertEqual(bundle["consumption_profiles"], [])
        self.assertEqual(len(bundle["bills"]), 1)
        self.assertEqual(
            bundle["service_terms"][0]["access_tariff"],
            "Synthetic tariff",
        )
        self.assertEqual(
            bundle["service_terms"][0]["commercial_product"],
            "Synthetic product",
        )
        self.assertEqual(
            bundle["service_terms"][0]["tariff"],
            "Synthetic product",
        )
        for private in (
            "private-contract",
            "private-invoice",
            "ES0021000000000000AA",
            "Private address",
            "ES0000000000000000000000",
            "private.invalid",
        ):
            self.assertNotIn(private, result)

    def test_api_and_pdf_reconcile_the_same_invoice(self) -> None:
        captured = {
            "/api/v1.2/contracts/electricity/999": {
                "body": {
                    "contract": {
                        "code": "private",
                        "activation_date": "2025-07-01",
                        "power_p1_kw": 4.6,
                        "power_p2_kw": 4.6,
                        "access_tariff": {"name": "Synthetic tariff"},
                    }
                }
            },
            "/api/v1.2/places/e_x/invoices/by_period": {
                "body": {
                    "periods": [
                        {
                            "type": "electricity",
                            "invoices": [
                                {
                                    "type": "electricity",
                                    "code": "invoice-code",
                                    "invoice_date": "2026-09-01",
                                    "date_due": "2026-09-20",
                                    "period_start_date": "2026-08-01",
                                    "period_end_date": "2026-08-31",
                                    "total_amount": 80,
                                    "residual_amount": 0,
                                    "consumption_kwh": 100,
                                    "payment_state": "paid",
                                    "invoice_lines": [],
                                }
                            ]
                        }
                    ]
                }
            },
            "/api/v1.2/contracts/electricity/999/consumption/months": {
                "body": {"periods": []}
            },
            "/api/v1.2/contracts/electricity/999/consumption/heatmap": {
                "body": {
                    "from": "2026-01-01",
                    "to": "2026-09-30",
                    "consumptions_average": [[0] * 7 for _ in range(24)],
                }
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "finance"
            core.init_ledger(root)
            draft_root = root / "ocr" / "draft"
            draft_root.mkdir(parents=True)
            draft = {
                "draft_id": "ocr-synthetic",
                "candidate_bundle": {
                    "providers": [
                        {"id": "pepe", "name": "Pepe Energy", "kind": "electricity"}
                    ],
                    "bills": [
                        {
                            "id": "ocr-bill-synthetic",
                            "provider_id": "pepe",
                            "period_start": "2026-08-01",
                            "period_end": "2026-08-31",
                            "issue_date": "2026-09-01",
                            "due_date": "2026-09-20",
                            "amount": 80,
                            "currency": "EUR",
                            "usage_kwh": 100,
                            "line_items": [
                                {"label": "Energy", "amount": 60},
                                {"label": "Taxes", "amount": 20},
                            ],
                            "source": "local PDF/image extraction",
                        }
                    ],
                    "service_terms": [],
                    "usage": [],
                    "meter_readings": [
                        {
                            "id": "meter-ocr",
                            "provider_id": "pepe",
                            "cups": "",
                            "meter_serial": "M-SYNTHETIC",
                            "at": "2026-08-31T00:00:00+00:00",
                            "reading_kwh": 100,
                            "kind": "actual",
                            "source": "local PDF/image extraction",
                        }
                    ],
                    "provider_messages": [
                        {
                            "id": "message-ocr",
                            "provider_id": "pepe",
                            "date": "2026-09-01",
                            "kind": "response",
                            "reference": "",
                            "summary": "Synthetic response.",
                            "response": "Synthetic response text.",
                            "source": "local PDF/image extraction",
                        }
                    ],
                },
            }
            (draft_root / "draft.json").write_text(json.dumps(draft), encoding="utf-8")
            other_root = root / "ocr" / "other"
            other_root.mkdir()
            other = {
                "draft_id": "ocr-other",
                "candidate_bundle": {
                    "providers": [
                        {"id": "other", "name": "Other", "kind": "electricity"}
                    ],
                    "bills": [
                        {
                            **draft["candidate_bundle"]["bills"][0],
                            "provider_id": "other",
                            "line_items": [{"label": "Wrong provider", "amount": 80}],
                        }
                    ],
                    "service_terms": [],
                    "usage": [],
                },
            }
            (other_root / "draft.json").write_text(
                json.dumps(other), encoding="utf-8"
            )
            baseline = Path(tmp) / "baseline.json"
            baseline.write_text(json.dumps(captured), encoding="utf-8")
            receipt = pepe.preview_file(root, baseline, with_ocr=True)
            preview = json.loads(
                (root / "import-previews" / f"{receipt['preview_id']}.json").read_text(
                    encoding="utf-8"
                )
            )
            bills = preview["fragment"]["bills"]
            self.assertEqual(len(bills), 1)
            self.assertEqual(len(bills[0]["line_items"]), 2)
            self.assertEqual(bills[0]["payment_status"], "paid")
            self.assertEqual(len(preview["fragment"]["meter_readings"]), 1)
            self.assertEqual(len(preview["fragment"]["provider_messages"]), 1)


if __name__ == "__main__":
    unittest.main()
