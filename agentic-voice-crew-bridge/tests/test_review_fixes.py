"""Regression tests for the 2026-10-02 backend review (VB-1..VB-22).

Offline: no socket leaves loopback, the control plane is patched, and every
data file lives in a temporary folder.
"""

from __future__ import annotations

import importlib
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from backend import credential_store, proxy_auth, server


class TempData(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        for name, value in (("DATA_DIR", root), ("CONFIG_PATH", root / "config.json"),
                            ("USAGE_PATH", root / "usage.json")):
            patcher = patch.object(server, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.root = root

    def write_config(self, value):
        server.CONFIG_PATH.write_text(json.dumps(value), encoding="utf-8")


class UsageLedger(TempData):
    def test_usage_get_cannot_erase_a_concurrent_reservation(self):  # VB-1
        config = server.default_config()
        self.write_config(config)
        real_read = server._read_usage
        entered, release = threading.Event(), threading.Event()
        calls = {"n": 0}

        def slow_first_read():
            calls["n"] += 1
            value = real_read()
            if calls["n"] == 1:
                entered.set()
                release.wait(5)
            return value

        with patch.object(server, "_read_usage", side_effect=slow_first_read):
            reader = threading.Thread(target=server._usage_response)
            reader.start()
            self.assertTrue(entered.wait(5))
            reserver = threading.Thread(target=server.policy_reserve, args=(
                {"operation": "voice", "provider": "local", "requestedMinutes": 5},))
            reserver.start()
            time.sleep(0.2)
            release.set()
            reader.join(5)
            reserver.join(5)
        usage = server._read_usage()
        self.assertEqual(usage["voiceMinutes"], 5)
        self.assertEqual(len(usage["reservations"]), 1)

    def test_unreadable_bytes_degrade_instead_of_raising(self):  # VB-4
        for path in (server.CONFIG_PATH, server.USAGE_PATH, server._usage_history_path()):
            path.write_bytes(b"\xff\xfe\xfa")
        config, error = server._read_config()
        self.assertTrue(error)
        self.assertEqual(config["caps"], server.default_config()["caps"])
        self.assertEqual(server._read_usage()["voiceMinutes"], 0.0)
        self.assertEqual(server._read_usage_history()["days"], {})

    def test_concurrent_writers_never_collide_on_one_temp_name(self):  # VB-10
        barrier = threading.Barrier(12)
        errors = []

        def write():
            barrier.wait()
            try:
                server._write_config(server.default_config())
            except Exception as exc:  # noqa: BLE001 - the test records any failure
                errors.append(exc)

        threads = [threading.Thread(target=write) for _ in range(12)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(10)
        self.assertEqual(errors, [])
        json.loads(server.CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertEqual([p.name for p in self.root.glob("*.tmp")], [])

    def test_a_reservation_open_at_midnight_is_charged_to_today(self):  # VB-14
        self.write_config(server.default_config())
        reserved = server.policy_reserve({"operation": "voice", "provider": "local", "requestedMinutes": 10})
        stored = json.loads(server.USAGE_PATH.read_text(encoding="utf-8"))
        stored["date"] = (date.today() - timedelta(days=1)).isoformat()
        server.USAGE_PATH.write_text(json.dumps(stored), encoding="utf-8")
        released = server.policy_release({"reservationId": reserved["reservationId"], "usedMinutes": 3},
                                         trust_measured_usage=True)
        self.assertTrue(released["released"])
        self.assertEqual(server._read_usage()["voiceMinutes"], 3.0)


class ProviderSave(TempData):
    def test_openai_is_not_a_provider_route(self):  # VB-2
        with patch.object(server, "_control_request") as remote:
            status, body = server.save_voice_provider("openai", {"model": "m", "enabled": False})
        self.assertEqual(status, 400)
        self.assertFalse(body["ok"])
        remote.assert_not_called()

    def test_an_unreadable_config_is_never_overwritten_and_nothing_is_forwarded(self):  # VB-3
        server.CONFIG_PATH.write_text('{"caps": {"voiceMinutesPerDay": 1}', encoding="utf-8")
        before = server.CONFIG_PATH.read_bytes()
        with patch.object(server, "_control_request", return_value=(200, {"response": {}})) as remote:
            status, body = server.save_voice_provider("openrouter", {"model": "x-ai/grok-4.6", "enabled": True})
        self.assertEqual(status, 409)
        self.assertFalse(body["appRoutingUpdated"])
        self.assertFalse(body["credentialForwarded"])
        remote.assert_not_called()
        self.assertEqual(server.CONFIG_PATH.read_bytes(), before)


class RuntimeProbe(TempData):
    def test_runtime_health_does_not_follow_a_redirect(self):  # VB-5
        hits = {"target": 0}

        class Target(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                hits["target"] += 1
                body = json.dumps({"ok": True, "effectiveBackend": "modular-cascade"}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        target = ThreadingHTTPServer(("127.0.0.1", 0), Target)
        port_b = target.server_address[1]

        class Redirect(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                self.send_response(302)
                self.send_header("Location", f"http://127.0.0.1:{port_b}/health")
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *args):
                pass

        bouncer = ThreadingHTTPServer(("127.0.0.1", 0), Redirect)
        for srv in (target, bouncer):
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            self.addCleanup(srv.server_close)
            self.addCleanup(srv.shutdown)
        config = server.default_config()
        config["integration"]["voiceRuntimeHealthUrl"] = f"http://127.0.0.1:{bouncer.server_address[1]}"
        self.write_config(config)
        result = server.voice_runtime_health("local-modular-cascade")
        self.assertFalse(result["available"])
        self.assertEqual(hits["target"], 0)

    def test_catalog_only_profile_says_so(self):  # VB-12
        result = server.voice_runtime_health("openrouter-gpt-audio-mini")
        self.assertEqual(result["state"], "catalog_only")
        self.assertNotIn("1.0", result["reason"])


class FakeHandler(server.Handler):
    def __init__(self, headers, body):  # noqa: D107 - no socket
        self.headers = headers
        self.rfile = io.BytesIO(body)


class RequestBodies(unittest.TestCase):
    def test_negative_length_is_refused_without_reading(self):  # VB-6
        handler = FakeHandler({"Content-Length": "-1"}, b"x" * 300000)
        payload, error, raw = handler._body()
        self.assertEqual((payload, error, raw), (None, "bad Content-Length", b""))
        self.assertEqual(handler.rfile.tell(), 0)

    def test_undecodable_body_is_invalid_json(self):  # VB-7
        handler = FakeHandler({"Content-Length": "2"}, b"\xff\xfe")
        self.assertEqual(handler._body()[1], "invalid JSON")


class Policy(TempData):
    def cloud_config(self, usd):
        config = server.default_config()
        config["modelRouting"]["providers"]["grok"]["enabled"] = True
        config["caps"]["requireAuthoritativeCloudUsage"] = False
        config["caps"]["cloudUsdPerDay"] = usd
        self.write_config(config)

    def test_a_zero_cloud_spend_cap_refuses_cloud(self):  # VB-11
        self.cloud_config(0)
        result = server.policy_check({"operation": "voice", "provider": "grok", "requestedMinutes": 1})
        self.assertFalse(result["allowed"])
        self.assertIn("cloud spend cap", result["reason"])

    def test_cloud_spend_is_reported_as_not_metered(self):  # VB-11
        self.cloud_config(5)
        result = server.policy_check({"operation": "voice", "provider": "grok", "requestedMinutes": 1})
        self.assertTrue(result["allowed"])
        self.assertIn("not-metered", result["cloudSpend"])

    def test_a_bad_cap_type_falls_back_and_is_reported(self):  # VB-15
        self.write_config({"caps": {"maxToolCallsPerTurn": "x", "voiceMinutesPerDay": "lots"}})
        config, error = server._read_config()
        self.assertEqual(config["caps"]["maxToolCallsPerTurn"], 12)
        self.assertIn("maxToolCallsPerTurn", error)
        result = server.policy_check({"operation": "voice", "provider": "local", "requestedMinutes": 1})
        self.assertTrue(result["allowed"])


class Validation(unittest.TestCase):
    def test_catalog_only_and_deprecated_profiles_are_not_selectable(self):  # VB-12
        for agent in ("openrouter-gpt-audio-mini", "xai-grok-voice-think-fast-1"):
            with self.subTest(agent=agent):
                with self.assertRaises(ValueError):
                    server.validate_config({"voice": {"defaultAgentId": agent}})
                with self.assertRaises(ValueError):
                    server.validate_config({"voice": {"roleAgents": {"planning": agent}}})
        self.assertEqual(set(server.SELECTABLE_AGENT_IDS), set(server.VOICE_RUNTIME_BACKENDS))
        status, _ = server.start_voice_session({"sessionKey": "chat-1", "agentId": "openrouter-gpt-audio-mini"})
        self.assertEqual(status, 400)

    def test_an_omitted_role_model_keeps_its_default(self):  # VB-16
        clean = server.validate_config({"modelRouting": {"roles": {"planning": {"provider": "local"}}}})
        self.assertEqual(clean["modelRouting"]["roles"]["planning"]["model"], "auto")

    def test_a_validated_control_url_is_stored_unchanged(self):  # VB-17
        url = "http://127.0.0.1:8890/" + "a" * 380
        clean = server.validate_config({"integration": {"agenticVoiceControlUrl": url}})
        self.assertEqual(clean["integration"]["agenticVoiceControlUrl"], url)

    def test_tailnet_suggestion_is_only_a_valid_magicdns_host(self):  # VB-18
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            with patch.object(server, "KIROCREW_CONFIG_PATH", path):
                for url, expected in (("http://127.0.0.1:7777", None), ("http://dash.example.com", None),
                                      ("https://mac.tail1234.ts.net:8443", "mac.tail1234.ts.net")):
                    with self.subTest(url=url):
                        path.write_text(json.dumps({"dashboard": {"url": url}}), encoding="utf-8")
                        self.assertEqual(server.kirocrew_dashboard_host(), expected)

    def test_one_version_everywhere(self):  # VU-25
        manifest = json.loads((Path(server.APP_ROOT) / "app.json").read_text(encoding="utf-8"))
        ui = json.loads((Path(server.APP_ROOT) / "ui" / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(server.APP_VERSION, manifest["version"])
        self.assertEqual(ui["version"], manifest["version"])
        self.assertTrue(server.Handler.server_version.endswith(manifest["version"]))


class Redaction(unittest.TestCase):
    def test_a_boolean_configured_flag_survives_and_secrets_do_not(self):  # VU-21
        value = server._redact_remote({"credentialConfigured": True, "credential": "x", "apiKey": "y",
                                       "tokenConfigured": "not-a-bool"})
        self.assertEqual(value, {"credentialConfigured": True})


class Credentials(unittest.TestCase):
    def test_module_imports_without_pwd_and_returns_nothing(self):  # VB-8
        with patch.dict(sys.modules, {"pwd": None}):
            module = importlib.reload(credential_store)
            try:
                self.assertIsNone(module.pwd)
                with patch.object(module.sys, "platform", "darwin"):
                    self.assertEqual(module.get_agent_gateway_token(), "")
            finally:
                pass
        importlib.reload(credential_store)


class UiSourceAndBundle(unittest.TestCase):
    """Each 2026-10-02 UI fix is in ui/src and in the hand-mirrored ui/dist bundle."""

    ROOT = Path(__file__).resolve().parents[1] / "ui"

    def pair(self, src, dist):
        return (self.ROOT / "src" / src).read_text(encoding="utf-8"), (self.ROOT / "dist" / dist).read_text(encoding="utf-8")

    def test_session_control_fixes(self):
        for text in self.pair("SessionControl.tsx", "session-control.mjs"):
            self.assertTrue("entry.provider === 'grok'" in text or 'entry.provider === "grok"' in text)
            self.assertIn("grid-cols-4 gap-1", text)
            self.assertNotIn("Voice orchestrator", text)
            self.assertNotIn("sessionKeyRef.current === sessionKey) setBusy(false)", text)

    def test_page_fixes(self):
        for text in self.pair("App.tsx", "index.mjs"):
            self.assertNotIn("Local voice runtime ready", text)
            self.assertIn("openrouter-grok-voice-pipeline", text)
            self.assertIn("catalog_only", text)
            self.assertNotIn("disabled={agent.status === 'deprecated'}", text)
            self.assertNotIn('disabled: agent.status === "deprecated"', text)


class Signatures(unittest.TestCase):
    def test_non_ascii_signature_is_refused_not_raised(self):  # VB-22
        header = f"{int(time.time())}:\u00e9\udcff"
        self.assertFalse(proxy_auth.verify_proxy_request(header, method="GET", target="/api/config",
                                                         body=b"", secret="s"))


if __name__ == "__main__":
    unittest.main()
