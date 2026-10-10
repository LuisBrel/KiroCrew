from __future__ import annotations

import json
import threading
import unittest
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend import server


@contextmanager
def isolated_store(config: dict | None = None):
    with TemporaryDirectory() as temp:
        root = Path(temp)
        with (
            patch.object(server, "DATA_DIR", root),
            patch.object(server, "CONFIG_PATH", root / "config.json"),
            patch.object(server, "USAGE_PATH", root / "usage.json"),
        ):
            server._write_config(config or server.default_config())
            yield root


class PolicyProviderContractTests(unittest.TestCase):
    def test_concurrent_reservations_never_exceed_daily_cap(self) -> None:
        config = server.default_config()
        config["caps"].update({
            "voiceMinutesPerDay": 3,
            "maxTotalMinutesPerDay": 3,
            "maxTurnMinutes": 1,
        })
        workers = 8
        start_gate = threading.Barrier(workers)
        request = {
            "operation": "voice",
            "provider": "local",
            "requestedMinutes": 1,
            "toolCalls": 0,
        }

        with isolated_store(config):
            def reserve(_: int) -> dict:
                start_gate.wait(timeout=5)
                return server.policy_reserve(request)

            with ThreadPoolExecutor(max_workers=workers) as pool:
                results = list(pool.map(reserve, range(workers)))

            admitted = [result for result in results if result.get("allowed")]
            self.assertEqual(len(admitted), 3)
            self.assertEqual(
                len({result["reservationId"] for result in admitted}),
                len(admitted),
            )
            self.assertEqual(server._usage_response()["admitted"]["voiceMinutes"], 3.0)
            self.assertEqual(server._usage_response()["activeReservations"], 3)

    def test_policy_caps_are_inclusive_but_reject_excess(self) -> None:
        config = server.default_config()
        config["caps"].update({
            "voiceMinutesPerDay": 2,
            "agentMinutesPerDay": 2,
            "maxTurnMinutes": 2,
            "maxTotalMinutesPerDay": 3,
            "maxToolCallsPerTurn": 2,
        })

        with isolated_store(config):
            admitted = server.policy_reserve({
                "operation": "voice",
                "provider": "local",
                "requestedMinutes": 2,
                "toolCalls": 2,
            })
            self.assertTrue(admitted["allowed"])

            voice_overage = server.policy_check({
                "operation": "voice",
                "provider": "local",
                "requestedMinutes": 1,
                "toolCalls": 0,
            })
            self.assertFalse(voice_overage["allowed"])
            self.assertEqual(voice_overage["reason"], "voiceMinutes daily cap reached")

            total_overage = server.policy_check({
                "operation": "agent_turn",
                "provider": "local",
                "requestedMinutes": 2,
                "toolCalls": 0,
            })
            self.assertFalse(total_overage["allowed"])
            self.assertEqual(total_overage["reason"], "total daily minute cap reached")

            turn_overage = server.policy_check({
                "operation": "agent_turn",
                "provider": "local",
                "requestedMinutes": 3,
                "toolCalls": 0,
            })
            self.assertFalse(turn_overage["allowed"])
            self.assertEqual(turn_overage["reason"], "requested duration exceeds maxTurnMinutes")

            tool_overage = server.policy_check({
                "operation": "agent_turn",
                "provider": "local",
                "requestedMinutes": 1,
                "toolCalls": 3,
            })
            self.assertFalse(tool_overage["allowed"])
            self.assertEqual(tool_overage["reason"], "requested tool calls exceed maxToolCallsPerTurn")

    def test_invalid_release_payloads_do_not_release_active_reservation(self) -> None:
        with isolated_store():
            admitted = server.policy_reserve({
                "operation": "voice",
                "provider": "local",
                "requestedMinutes": 1,
                "toolCalls": 1,
            })
            reservation_id = admitted["reservationId"]

            for payload in (None, {}, {"reservationId": None}, {"reservationId": "missing"}, "invalid"):
                released = server.policy_release(payload)
                self.assertFalse(released["released"], payload)
                self.assertEqual(server._usage_response()["activeReservations"], 1)

            released = server.policy_release(
                {"reservationId": reservation_id, "usedMinutes": 0.25},
                trust_measured_usage=True,
            )
            self.assertTrue(released["released"])
            self.assertEqual(released["chargedMinutes"], 0.25)
            self.assertEqual(server._usage_response()["activeReservations"], 0)
            self.assertEqual(server._usage_response()["admitted"]["totalMinutes"], 0.25)

    def test_public_release_cannot_underreport_reserved_minutes(self) -> None:
        with isolated_store():
            admitted = server.policy_reserve({
                "operation": "voice",
                "provider": "local",
                "requestedMinutes": 1,
                "toolCalls": 0,
            })
            released = server.policy_release({
                "reservationId": admitted["reservationId"],
                "usedMinutes": 0,
            })
            self.assertTrue(released["released"])
            self.assertEqual(released["chargedMinutes"], 1)

    def test_existing_xai_model_ids_are_exact_and_reject_embedded_whitespace(self) -> None:
        models = {
            profile["id"]: profile["model"]
            for profile in server.voice_agent_profiles()
            if profile["provider"] == "grok"
        }
        self.assertEqual(models, {
            "xai-grok-voice-think-fast-2": "grok-voice-think-fast-2.0",
            "xai-grok-voice-think-fast-1": "grok-voice-think-fast-1.0",
        })
        self.assertEqual(
            server.VOICE_RUNTIME_BACKENDS["xai-grok-voice-think-fast-2"],
            "xai-grok-voice-think-fast-2.0",
        )

        config = server.default_config()
        config["modelRouting"]["providers"]["grok"] = {
            "enabled": True,
            "defaultModel": "grok-voice-think-fast-2.0",
            "allowedModels": ["grok-voice-think-fast-2.0"],
        }
        clean = server.validate_config(config)
        self.assertEqual(
            clean["modelRouting"]["providers"]["grok"]["defaultModel"],
            "grok-voice-think-fast-2.0",
        )

        for invalid_model in ("grok-voice-think-fast-2.0 extra", "grok-voice-think-fast-2.0\nsuffix"):
            config["modelRouting"]["providers"]["grok"]["defaultModel"] = invalid_model
            with self.assertRaisesRegex(ValueError, "single exact model ID"):
                server.validate_config(config)

    def test_local_voice_routes_have_exact_runtime_backends(self) -> None:
        local_profiles = {
            profile["id"]: profile["model"]
            for profile in server.voice_agent_profiles()
            if profile["provider"] == "local"
        }
        self.assertEqual(local_profiles, {
            "local-modular-cascade": "modular-cascade",
        })
        self.assertEqual(
            {key: server.VOICE_RUNTIME_BACKENDS[key] for key in local_profiles},
            local_profiles,
        )

    def test_usage_response_reports_today_week_and_month_totals(self) -> None:
        today = date.today()
        with isolated_store() as root:
            history = {
                "version": 1,
                "days": {
                    (today - timedelta(days=3)).isoformat(): {
                        "voiceMinutes": 2.5, "agentMinutes": 0.0, "totalMinutes": 2.5, "toolCalls": 0,
                    },
                    (today - timedelta(days=20)).isoformat(): {
                        "voiceMinutes": 5.0, "agentMinutes": 0.0, "totalMinutes": 5.0, "toolCalls": 0,
                    },
                    (today - timedelta(days=100)).isoformat(): {
                        "voiceMinutes": 9.0, "agentMinutes": 0.0, "totalMinutes": 9.0, "toolCalls": 0,
                    },
                },
            }
            (root / "usage-history.json").write_text(json.dumps(history), encoding="utf-8")

            admitted = server.policy_reserve({
                "operation": "voice",
                "provider": "local",
                "requestedMinutes": 10,
                "toolCalls": 0,
            })
            server.policy_release(
                {"reservationId": admitted["reservationId"], "usedMinutes": 3.0},
                trust_measured_usage=True,
            )

            totals = server._usage_response()["totals"]
            self.assertEqual(
                totals["voiceMinutes"],
                {"today": 3.0, "week": 5.5, "month": 10.5},
            )
            self.assertEqual(totals["totalMinutes"]["week"], 5.5)
            folded = json.loads((root / "usage-history.json").read_text(encoding="utf-8"))
            self.assertIn(today.isoformat(), folded["days"])
            self.assertEqual(folded["days"][today.isoformat()]["voiceMinutes"], 3.0)

    def test_display_totals_exclude_an_open_reservation_hold(self) -> None:
        with isolated_store():
            admitted = server.policy_reserve({
                "operation": "voice",
                "provider": "local",
                "requestedMinutes": 10,
                "toolCalls": 0,
            })
            held = server._usage_response()["totals"]["voiceMinutes"]
            self.assertEqual(held, {"today": 0.0, "week": 0.0, "month": 0.0})
            server.policy_release(
                {"reservationId": admitted["reservationId"], "usedMinutes": 0.5},
                trust_measured_usage=True,
            )
            released = server._usage_response()["totals"]["voiceMinutes"]
            self.assertEqual(released, {"today": 0.5, "week": 0.5, "month": 0.5})

    def test_corrupt_usage_history_degrades_to_todays_totals(self) -> None:
        with isolated_store() as root:
            (root / "usage-history.json").write_text("{not json", encoding="utf-8")
            admitted = server.policy_reserve({
                "operation": "voice",
                "provider": "local",
                "requestedMinutes": 1,
                "toolCalls": 0,
            })
            server.policy_release(
                {"reservationId": admitted["reservationId"], "usedMinutes": 0.5},
                trust_measured_usage=True,
            )
            totals = server._usage_response()["totals"]
            self.assertEqual(
                totals["voiceMinutes"],
                {"today": 0.5, "week": 0.5, "month": 0.5},
            )

    def test_credential_redaction_removes_secret_fields_recursively(self) -> None:
        secret_values = {
            "api-key-value",
            "bearer-value",
            "authorization-header",
            "nested-secret",
            "password-value",
        }
        redacted = server._redact_remote({
            "apiKey": "api-key-value",
            "headers": [{"Authorization": "authorization-header", "state": "ready"}],
            "nested": {
                "bearerToken": "bearer-value",
                "credentials": {"password": "password-value"},
                "items": [{"secret": "nested-secret", "value": 7}],
            },
        })

        rendered = json.dumps(redacted, sort_keys=True)
        for secret in secret_values:
            self.assertNotIn(secret, rendered)
        self.assertNotIn("apiKey", rendered)
        self.assertNotIn("Authorization", rendered)
        self.assertEqual(redacted["headers"][0]["state"], "ready")
        self.assertEqual(redacted["nested"]["items"][0]["value"], 7)


if __name__ == "__main__":
    unittest.main()
