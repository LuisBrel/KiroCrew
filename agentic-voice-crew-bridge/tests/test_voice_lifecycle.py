from __future__ import annotations

import hmac
import os
import threading
import time
import unittest
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from backend import server


class VoiceLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        with server.VOICE_SESSION_LOCK:
            server.VOICE_SESSIONS.clear()

    def tearDown(self) -> None:
        with server.VOICE_SESSION_LOCK:
            server.VOICE_SESSIONS.clear()

    def _start_payload(self) -> dict[str, object]:
        return {
            "sessionKey": "dashboard:voice-lifecycle",
            "agentId": "local-modular-cascade",
            "maxMinutes": 5,
            "idleSeconds": 30,
        }

    def test_double_start_has_one_health_check_and_one_reservation(self) -> None:
        entered_health = threading.Event()
        release_health = threading.Event()

        def health(_: str) -> dict[str, object]:
            entered_health.set()
            release_health.wait(timeout=2)
            return {"available": True, "requestedBackend": "modular-cascade"}

        with TemporaryDirectory() as temp:
            root = Path(temp)
            with (
                patch.object(server, "DATA_DIR", root),
                patch.object(server, "CONFIG_PATH", root / "config.json"),
                patch.object(server, "USAGE_PATH", root / "usage.json"),
                patch.object(server, "voice_runtime_health", side_effect=health) as runtime_health,
                patch.object(server, "_agent_gateway_token", return_value="test-admission-key"),
                patch.object(server, "policy_reserve", wraps=server.policy_reserve) as reserve,
            ):
                server._write_config(server.default_config())
                first_result: list[tuple[int, dict[str, object]]] = []
                thread = threading.Thread(target=lambda: first_result.append(server.start_voice_session(self._start_payload())))
                thread.start()
                self.assertTrue(entered_health.wait(timeout=2))
                second_status, second_body = server.start_voice_session(self._start_payload())
                release_health.set()
                thread.join(timeout=2)

        self.assertEqual(second_status, 409)
        self.assertIn("starting or active", str(second_body["reason"]))
        self.assertEqual(first_result[0][0], 200)
        self.assertEqual(runtime_health.call_count, 1)
        self.assertEqual(reserve.call_count, 1)

    def test_failed_health_and_reservation_clear_the_starting_claim(self) -> None:
        with patch.object(server, "voice_runtime_health", return_value={"available": False, "reason": "offline"}), \
                patch.object(server, "policy_reserve") as reserve:
            health_status, _ = server.start_voice_session(self._start_payload())
        self.assertEqual(health_status, 503)
        reserve.assert_not_called()
        self.assertNotIn("dashboard:voice-lifecycle", server.VOICE_SESSIONS)

        with patch.object(server, "voice_runtime_health", side_effect=RuntimeError("unavailable")):
            health_exception_status, _ = server.start_voice_session(self._start_payload())
        self.assertEqual(health_exception_status, 503)
        self.assertNotIn("dashboard:voice-lifecycle", server.VOICE_SESSIONS)

        with patch.object(server, "voice_runtime_health", return_value={"available": True, "requestedBackend": "modular-cascade"}), \
                patch.object(server, "_agent_gateway_token", return_value="test-admission-key"), \
                patch.object(server, "policy_reserve", return_value={"allowed": False, "reason": "cap reached"}):
            reserve_status, _ = server.start_voice_session(self._start_payload())
        self.assertEqual(reserve_status, 409)
        self.assertNotIn("dashboard:voice-lifecycle", server.VOICE_SESSIONS)

        with patch.object(server, "voice_runtime_health", return_value={"available": True, "requestedBackend": "modular-cascade"}), \
                patch.object(server, "_agent_gateway_token", return_value="test-admission-key"), \
                patch.object(server, "policy_reserve", side_effect=OSError("ledger unavailable")):
            reserve_exception_status, _ = server.start_voice_session(self._start_payload())
        self.assertEqual(reserve_exception_status, 503)
        self.assertNotIn("dashboard:voice-lifecycle", server.VOICE_SESSIONS)

    def test_runtime_health_preserves_actionable_qualification_detail(self) -> None:
        backend = server.VOICE_RUNTIME_BACKENDS["xai-grok-voice-think-fast-2"]
        payload = {
            "ok": False,
            "effectiveBackend": backend,
            "state": "qualification_pending",
            "qualificationReason": "receipt_missing",
            "detail": "A saved xAI credential and one successful bounded realtime canary are required.",
            "sourceRevision": "a" * 40,
            "capabilities": {},
        }
        class Response(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *_args): return False

        # The probe uses the same no-proxy, no-redirect opener as the control plane (VB-5).
        opener = SimpleNamespace(open=lambda _request, timeout=3: Response(json.dumps(payload).encode("utf-8")))
        with patch.object(server, "build_opener", return_value=opener):
            health = server.voice_runtime_health("xai-grok-voice-think-fast-2")

        self.assertFalse(health["available"])
        self.assertEqual(health["state"], "qualification_pending")
        self.assertEqual(health["qualificationReason"], "receipt_missing")
        self.assertIn("bounded realtime canary", health["reason"])
        self.assertEqual(health["sourceRevision"], "a" * 40)

    def test_websocket_url_allows_only_loopback_or_the_administrator_trusted_tailnet_device(self) -> None:
        self.assertEqual(
            server._runtime_url("ws://127.0.0.1:8888/ws", websocket=True),
            "ws://127.0.0.1:8888/ws",
        )
        self.assertEqual(
            server._runtime_url(
                "wss://studio.example.ts.net:8443/ws",
                websocket=True,
                trusted_tailnet_host="studio.example.ts.net",
            ),
            "wss://studio.example.ts.net:8443/ws",
        )
        for url in (
            "wss://voice.example.test/ws",
            "ws://studio.example.ts.net/ws",
            "ws://192.0.2.10/ws",
            "wss://studio.example.ts.net/ws?voice_session_id=forged",
        ):
            with self.assertRaises(ValueError):
                server._runtime_url(url, websocket=True, trusted_tailnet_host="studio.example.ts.net")

    def test_control_bearer_is_never_sent_to_an_arbitrary_https_host(self) -> None:
        config = server.default_config()
        config["integration"]["agenticVoiceControlUrl"] = "https://untrusted.example.test"
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with (
                patch.object(server, "DATA_DIR", root),
                patch.object(server, "CONFIG_PATH", root / "config.json"),
                patch.object(server, "_agent_gateway_token", return_value="test-bearer"),
                patch("backend.server.build_opener") as opener,
            ):
                server._write_config(config)
                status, body = server._control_request("/control/v1/health")
        self.assertEqual(status, 400)
        self.assertIn("administrator-trusted Tailnet device", str(body["reason"]))
        opener.assert_not_called()

    def test_admission_ticket_binds_session_backend_and_expiry(self) -> None:
        token = "test-admission-key"
        url = server._voice_websocket_url(
            "wss://studio.example.ts.net:8443/ws?transport=websocket",
            voice_session_id="voice-claim-1",
            backend="modular-cascade",
            session_expires_at=1_700_000_300,
            admission_expires_at=1_700_000_000,
            tool_limit=12,
            token=token,
            trusted_tailnet_host="studio.example.ts.net",
        )
        query = parse_qs(urlparse(url).query)
        self.assertEqual(query["client"], ["kirocrew-web"])
        self.assertEqual(query["voice_session_id"], ["voice-claim-1"])
        self.assertEqual(query["voice_backend"], ["modular-cascade"])
        self.assertEqual(query["voice_expires_at"], ["1700000300"])
        self.assertEqual(query["voice_admission_expires_at"], ["1700000000"])
        self.assertEqual(query["voice_admission_v"], ["1"])
        self.assertEqual(query["voice_tool_limit"], ["12"])
        expected = server._voice_admission_signature(
            token,
            "kirocrew-web",
            "voice-claim-1",
            "modular-cascade",
            1_700_000_300,
            1_700_000_000,
            "1",
        )
        self.assertTrue(hmac.compare_digest(query["voice_admission"][0], expected))
        for altered in (
            server._voice_admission_signature(
                token,
                "other-client",
                "voice-claim-1",
                "modular-cascade",
                1_700_000_300,
                1_700_000_000,
                "1",
            ),
            server._voice_admission_signature(
                token,
                "kirocrew-web",
                "voice-claim-2",
                "modular-cascade",
                1_700_000_300,
                1_700_000_000,
                "1",
            ),
            server._voice_admission_signature(
                token,
                "kirocrew-web",
                "voice-claim-1",
                "other-backend",
                1_700_000_300,
                1_700_000_000,
                "1",
            ),
            server._voice_admission_signature(
                token,
                "kirocrew-web",
                "voice-claim-1",
                "modular-cascade",
                1_700_000_301,
                1_700_000_000,
                "1",
            ),
            server._voice_admission_signature(
                token,
                "kirocrew-web",
                "voice-claim-1",
                "modular-cascade",
                1_700_000_300,
                1_700_000_001,
                "1",
            ),
            server._voice_admission_signature(
                token,
                "kirocrew-web",
                "voice-claim-1",
                "modular-cascade",
                1_700_000_300,
                1_700_000_000,
                "2",
            ),
            server._voice_admission_signature(
                token,
                "kirocrew-web",
                "voice-claim-1",
                "modular-cascade",
                1_700_000_300,
                1_700_000_000,
                "1",
                tool_limit=11,
            ),
        ):
            self.assertFalse(hmac.compare_digest(query["voice_admission"][0], altered))

    def test_keychain_fallback_is_used_only_when_minimal_env_has_no_token(self) -> None:
        with patch.dict(os.environ, {"AGENT_GATEWAY_TOKEN": ""}), \
                patch.object(server.credential_store, "get_agent_gateway_token", return_value="keychain-test-token") as keychain:
            self.assertEqual(server._agent_gateway_token(), "keychain-test-token")
        keychain.assert_called_once_with()

        with patch.dict(os.environ, {"AGENT_GATEWAY_TOKEN": "environment-test-token"}), \
                patch.object(server.credential_store, "get_agent_gateway_token", return_value="keychain-test-token") as keychain:
            self.assertEqual(server._agent_gateway_token(), "environment-test-token")
        keychain.assert_not_called()

    def test_keychain_lookup_binds_exact_current_account_and_service(self) -> None:
        from backend import credential_store

        completed = SimpleNamespace(returncode=0, stdout="test-keychain-token\n")
        fake_pwd = SimpleNamespace(getpwuid=lambda uid: SimpleNamespace(pw_name="voice-owner"))
        with patch.object(credential_store.sys, "platform", "darwin"), \
                patch.object(credential_store.os, "getuid", return_value=501, create=True), \
                patch.object(credential_store, "pwd", fake_pwd), \
                patch.object(credential_store.subprocess, "run", return_value=completed) as run:
            self.assertEqual(credential_store.get_agent_gateway_token(), "test-keychain-token")
        run.assert_called_once_with(
            [
                "/usr/bin/security",
                "find-generic-password",
                "-a",
                "voice-owner",
                "-s",
                "Agentic Voice Gateway Token",
                "-w",
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
        )

    def test_cancelled_claim_after_reservation_releases_exactly_once(self) -> None:
        def reserve_then_cancel(_: object) -> dict[str, object]:
            status, _ = server.stop_voice_session({"sessionKey": "dashboard:voice-lifecycle"})
            self.assertEqual(status, 200)
            return {
                "allowed": True,
                "reservationId": "cancelled-reservation",
                "usageSource": "app-admission-ledger",
                "enforcement": "app-action-gate-only",
            }

        with patch.object(server, "voice_runtime_health", return_value={"available": True, "requestedBackend": "modular-cascade"}), \
                patch.object(server, "_agent_gateway_token", return_value="test-admission-key"), \
                patch.object(server, "policy_reserve", side_effect=reserve_then_cancel), \
                patch.object(server, "policy_release", return_value={"released": True}) as release:
            status, body = server.start_voice_session(self._start_payload())
        self.assertEqual(status, 409)
        self.assertEqual(body["reason"], "voice admission was cancelled")
        release.assert_called_once_with({
            "reservationId": "cancelled-reservation",
            "usedMinutes": 0,
        }, trust_measured_usage=True)
        self.assertNotIn("dashboard:voice-lifecycle", server.VOICE_SESSIONS)

    def test_sequential_starts_use_distinct_claim_ids_in_admission_urls(self) -> None:
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with (
                patch.object(server, "DATA_DIR", root),
                patch.object(server, "CONFIG_PATH", root / "config.json"),
                patch.object(server, "USAGE_PATH", root / "usage.json"),
                patch.object(server, "voice_runtime_health", return_value={"available": True, "requestedBackend": "modular-cascade"}),
                patch.object(server, "_agent_gateway_token", return_value="test-admission-key"),
            ):
                server._write_config(server.default_config())
                first_status, first = server.start_voice_session(self._start_payload())
                self.assertEqual(first_status, 200)
                server.stop_voice_session({"sessionKey": "dashboard:voice-lifecycle"})
                second_status, second = server.start_voice_session(self._start_payload())
                self.assertEqual(second_status, 200)
        first_query = parse_qs(urlparse(first["webSocketUrl"]).query)
        second_query = parse_qs(urlparse(second["webSocketUrl"]).query)
        self.assertNotEqual(first_query["voice_session_id"], second_query["voice_session_id"])
        self.assertNotEqual(first["session"]["voiceSessionId"], second["session"]["voiceSessionId"])

    def test_stale_voice_session_stop_cannot_release_a_newer_session(self) -> None:
        old_id = "a" * 32
        new_id = "b" * 32
        with server.VOICE_SESSION_LOCK:
            server.VOICE_SESSIONS["dashboard:voice-lifecycle"] = {
                "state": "active",
                "voiceSessionId": new_id,
                "reservationId": "new-reservation",
            }
        with patch.object(server, "policy_release", return_value={"released": True}) as release:
            stale_status, stale = server.stop_voice_session({
                "sessionKey": "dashboard:voice-lifecycle",
                "voiceSessionId": old_id,
            })
            self.assertEqual(stale_status, 200)
            self.assertFalse(stale["stopped"])
            self.assertEqual(stale["reservationDisposition"], "superseded")
            self.assertIn("dashboard:voice-lifecycle", server.VOICE_SESSIONS)
            release.assert_not_called()

            exact_status, exact = server.stop_voice_session({
                "sessionKey": "dashboard:voice-lifecycle",
                "voiceSessionId": new_id,
            })
        self.assertEqual(exact_status, 200)
        self.assertTrue(exact["stopped"])
        self.assertTrue(exact["reservationReleased"])
        release.assert_called_once_with(
            {"reservationId": "new-reservation"},
            trust_measured_usage=True,
        )

    def test_reconcile_removes_expired_record_and_releases_its_reservation(self) -> None:
        with server.VOICE_SESSION_LOCK:
            server.VOICE_SESSIONS["dashboard:expired"] = {
                "state": "active",
                "expiresAt": time.time() - 1,
                "reservationId": "expired-reservation",
            }
        with patch.object(server, "policy_release", return_value={"released": True}) as release:
            self.assertEqual(server._reconcile_voice_sessions(), 1)
        release.assert_called_once_with({"reservationId": "expired-reservation"})
        self.assertNotIn("dashboard:expired", server.VOICE_SESSIONS)


if __name__ == "__main__":
    unittest.main()
