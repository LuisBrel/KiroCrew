from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from backend import proxy_auth, server


class BridgeContractTests(unittest.TestCase):
    def test_voice_cards_render_the_selected_runtime_health_record(self) -> None:
        source = (Path(__file__).resolve().parents[1] / "ui/src/App.tsx").read_text(encoding="utf-8")
        self.assertIn("runtimeStatus(agentRuntime[cloudAgent.id])", source)
        self.assertIn("runtimeStatus(agentRuntime[agent.id])", source)
        self.assertNotIn("runtimeStatus(cloudAgent,", source)
        self.assertNotIn("runtimeStatus(agent, agentRuntime", source)
        self.assertIn("case 'qualification_pending'", source)

    def test_cloud_profile_save_never_clobbers_stored_instructions(self) -> None:
        # The xAI qualification receipt is bound to the exact
        # (model, voice, instructions, allowToolProposals) tuple. A save that
        # reverted the persisted instructions to a hardcoded string silently
        # invalidated that receipt and failed the route closed until a fresh
        # canary ran. The app page must re-send the runtime's persisted value
        # and keep the literal only as a named fallback for a profile that has
        # no stored instructions yet.
        root = Path(__file__).resolve().parents[1]
        for relative in ("ui/src/App.tsx", "ui/dist/index.mjs"):
            content = (root / relative).read_text(encoding="utf-8")
            self.assertIn("FALLBACK_VOICE_PROFILE_INSTRUCTIONS", content)
            self.assertIn("current?.instructions", content)

    def test_openrouter_catalog_describes_current_committed_turn_limits(self) -> None:
        profile = next(
            row for row in server.VOICE_AGENT_PROFILES
            if row["id"] == "openrouter-grok-voice-pipeline"
        )
        self.assertEqual(profile["mode"], "committed turn: STT → agent → TTS")
        self.assertEqual(profile["realtime"], "committed-turn")
        self.assertEqual(profile["toolCalling"], "disabled in V1")
        self.assertEqual(
            server._wire_from_health("openrouter-grok-voice-pipeline", {}),
            {
                "inputSampleRate": 16000,
                "outputSampleRate": 24000,
                "channels": 1,
                "format": "pcm_s16le",
                "explicitCommit": True,
                "trustedTailnetHost": "",
            },
        )

    def test_direct_xai_wire_matches_the_runtimes_canonical_16khz_contract(self) -> None:
        # The xAI route's audio reaches the browser through the runtime adapter,
        # which resamples upstream 24 kHz PCM to the canonical 16 kHz WS and
        # sends binary frames (no per-frame rate tag). Declaring 24 kHz here
        # played those 16 kHz frames 1.5x fast with a raised pitch.
        wire = server._wire_from_health("xai-grok-voice-think-fast-2", {})
        self.assertEqual(wire["inputSampleRate"], 16000)
        self.assertEqual(wire["outputSampleRate"], 16000)

    def test_direct_xai_catalog_never_claims_direct_tool_execution(self) -> None:
        profile = next(row for row in server.VOICE_AGENT_PROFILES if row["id"] == "xai-grok-voice-think-fast-2")
        self.assertEqual(profile["toolCalling"], "proposal-only; host approval required")
        self.assertIn("never execute directly", profile["notes"])

    def test_trusted_tailnet_host_is_owner_configured_exact_lowercase_or_empty(self) -> None:
        self.assertEqual(server._validated_trusted_tailnet_host(""), "")
        self.assertEqual(server._validated_trusted_tailnet_host("studio.example.ts.net"), "studio.example.ts.net")
        for invalid in ("Studio.example.ts.net", "studio.example.ts.net.", " studio.example.ts.net", "voice.example.test"):
            with self.assertRaises(ValueError):
                server._validated_trusted_tailnet_host(invalid)

        config = server.default_config()
        config["integration"]["trustedTailnetHost"] = "studio.example.ts.net"
        self.assertEqual(server._config_trusted_tailnet_host(config), "studio.example.ts.net")
        self.assertEqual(
            server._wire_from_health("openrouter-grok-voice-pipeline", {}, server._config_trusted_tailnet_host(config))["trustedTailnetHost"],
            "studio.example.ts.net",
        )

    def test_manifest_registers_the_voice_page_and_the_composer_control(self) -> None:
        manifest = json.loads((Path(__file__).resolve().parents[1] / "app.json").read_text(encoding="utf-8"))
        # Frontend entries resolve against the app's ``ui`` directory, so a
        # leading ``ui/`` would resolve to ``ui/ui/`` and 404 the bundle.
        self.assertEqual(manifest["ui"]["entry"], "dist/index.mjs")
        self.assertEqual(manifest["ui"]["pages"], [{
            "route": "/apps/agentic-voice-crew-bridge",
            "label": "Wanda",
            "icon": "Zap",
            "entryPoint": "dist/index.mjs",
        }])
        self.assertNotIn("sidebar", manifest["ui"])
        self.assertEqual(manifest["contributes"]["sessionControls"], [{
            "id": "voice-orchestrator",
            "entryPoint": "dist/session-control.mjs",
            "label": "Wanda",
            "icon": "Zap",
            "statusPath": "session-control/status",
        }])
        self.assertIn("/api/autonudge", manifest["permissions"]["api"])
        self.assertIn("/api/health", manifest["permissions"]["api"])
        # The app page reads the status readback; the permission matcher is
        # exact-path or boundary-prefix, so this entry is required.
        self.assertIn("/api/status", manifest["permissions"]["api"])

    def test_settings_control_edits_the_voice_profile_without_the_credential(self) -> None:
        root = Path(__file__).resolve().parents[1]
        source = (root / "ui/src/SessionControl.tsx").read_text(encoding="utf-8")
        built = (root / "ui/dist/session-control.mjs").read_text(encoding="utf-8")
        for content in (source, built):
            self.assertIn("Save voice settings", content)
            self.assertIn("Tool proposals", content)
            self.assertIn("Open full settings", content)
            self.assertIn("voice/providers/xai", content)
            self.assertIn("expectedRevision", content)
            self.assertNotIn("She follows the language you speak", content)
            # The credential is never re-sent from the composer: the reviewed
            # write-only handoff stays on the app page.
            self.assertNotIn("apiKey", content)

    def test_composer_exposes_loop_controls_without_goal_ui(self) -> None:
        root = Path(__file__).resolve().parents[1]
        source = (root / "ui/src/SessionControl.tsx").read_text(encoding="utf-8")
        built = (root / "ui/dist/session-control.mjs").read_text(encoding="utf-8")
        for content in (source, built):
            self.assertNotIn("Goal / next-step instruction", content)
            self.assertNotIn("Clear goal", content)
            self.assertIn("Loop instruction", content)
            self.assertIn("Add & start", content)
            self.assertIn("Save changes", content)
            self.assertIn("Stop", content)
            self.assertIn("Start", content)
            self.assertIn("Clear", content)

    def test_live_session_outlives_the_control_and_stops_only_by_limits(self) -> None:
        source = (Path(__file__).resolve().parents[1] / "ui/src/SessionControl.tsx").read_text(encoding="utf-8")
        self.assertIn("const liveListeners = new Set", source)
        self.assertIn("useSyncExternalStore", source)
        self.assertIn("sessionKeyRef.current", source)
        self.assertIn("previousSessionKey", source)
        self.assertIn("backend release is unconfirmed", source)
        self.assertIn("wakeLock", source)
        # Unmount, chat switch and backgrounding must never stop the call.
        self.assertNotIn("Voice stopped because the control closed", source)
        self.assertNotIn("Voice stopped because the active chat changed", source)
        self.assertNotIn("left the foreground", source)

    def test_tailnet_suggest_reads_the_kirocrew_dashboard_url(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.json"
            with patch.object(server, "KIROCREW_CONFIG_PATH", config_path):
                self.assertIsNone(server.kirocrew_dashboard_host())
                config_path.write_text(json.dumps({"dashboard": {"url": "https://studio.example.ts.net"}}))
                self.assertEqual(server.kirocrew_dashboard_host(), "studio.example.ts.net")
                config_path.write_text(json.dumps({"dashboard": {"url": ""}}))
                self.assertIsNone(server.kirocrew_dashboard_host())
                config_path.write_text("not json")
                self.assertIsNone(server.kirocrew_dashboard_host())

    def test_session_control_status_is_chat_scoped(self) -> None:
        with server.VOICE_SESSION_LOCK:
            server.VOICE_SESSIONS.clear()
            server.VOICE_SESSIONS["dashboard:one"] = {"label": "Local voice"}
        try:
            self.assertEqual(server.session_control_status("dashboard:one")["state"], "ok")
            self.assertEqual(server.session_control_status("dashboard:two")["state"], "none")
        finally:
            with server.VOICE_SESSION_LOCK:
                server.VOICE_SESSIONS.clear()

    def test_voice_start_fails_closed_before_reserving_when_runtime_is_down(self) -> None:
        with patch.object(server, "voice_runtime_health", return_value={"available": False, "reason": "offline"}), \
                patch.object(server, "policy_reserve") as reserve:
            status, body = server.start_voice_session({
                "sessionKey": "dashboard:chat-1",
                "agentId": "local-modular-cascade",
                "maxMinutes": 5,
                "idleSeconds": 30,
            })
        self.assertEqual(status, 503)
        self.assertFalse(body["ok"])
        reserve.assert_not_called()

    def test_voice_start_returns_exact_socket_and_stop_releases_reservation(self) -> None:
        config = server.default_config()
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(server, "DATA_DIR", root), \
                    patch.object(server, "CONFIG_PATH", root / "config.json"), \
                    patch.object(server, "USAGE_PATH", root / "usage.json"), \
                    patch.object(server, "voice_runtime_health", return_value={
                        "available": True,
                        "requestedBackend": "modular-cascade",
                    }), \
                    patch.object(server, "_agent_gateway_token", return_value="test-admission-key"):
                server._write_config(config)
                with server.VOICE_SESSION_LOCK:
                    server.VOICE_SESSIONS.clear()
                status, body = server.start_voice_session({
                    "sessionKey": "dashboard:chat-1",
                    "agentId": "local-modular-cascade",
                    "maxMinutes": 5,
                    "idleSeconds": 30,
                })
                self.assertEqual(status, 200)
                self.assertTrue(body["ok"])
                query = parse_qs(urlparse(body["webSocketUrl"]).query)
                self.assertEqual(query["client"], ["kirocrew-web"])
                self.assertEqual(query["voice_backend"], ["modular-cascade"])
                self.assertRegex(query["voice_session_id"][0], r"^[0-9a-f]{32}$")
                self.assertIn("voice_admission", query)
                self.assertEqual(body["session"]["voiceSessionId"], query["voice_session_id"][0])
                self.assertNotIn("reservationId", body["session"])
                self.assertEqual(body["wire"]["inputSampleRate"], 16000)
                self.assertEqual(body["wire"]["outputSampleRate"], 16000)
                stop_status, stopped = server.stop_voice_session({"sessionKey": "dashboard:chat-1"})
                self.assertEqual(stop_status, 200)
                self.assertTrue(stopped["reservationReleased"])

    def test_expired_voice_session_is_reconciled_and_releases_its_reservation(self) -> None:
        with server.VOICE_SESSION_LOCK:
            server.VOICE_SESSIONS.clear()
            server.VOICE_SESSIONS["dashboard:chat-1"] = {
                "label": "Local voice",
                "expiresAt": time.time() - 1,
                "reservationId": "expired-voice-reservation",
            }
        try:
            with patch.object(server, "policy_release", return_value={"released": True}) as release:
                self.assertEqual(server.session_control_status("dashboard:chat-1")["state"], "none")
            release.assert_called_once_with({"reservationId": "expired-voice-reservation"})
            self.assertNotIn("dashboard:chat-1", server.VOICE_SESSIONS)
        finally:
            with server.VOICE_SESSION_LOCK:
                server.VOICE_SESSIONS.clear()

    def test_stop_reports_expired_reservation_without_ambiguity(self) -> None:
        with server.VOICE_SESSION_LOCK:
            server.VOICE_SESSIONS.clear()
            server.VOICE_SESSIONS["dashboard:chat-1"] = {"reservationId": "expired"}
        try:
            with patch.object(server, "policy_release", return_value={"released": False, "reason": "expired"}):
                status, body = server.stop_voice_session({"sessionKey": "dashboard:chat-1"})
            self.assertEqual(status, 200)
            self.assertTrue(body["stopped"])
            self.assertFalse(body["reservationReleased"])
            self.assertEqual(body["reservationDisposition"], "already-expired-or-finalized")
        finally:
            with server.VOICE_SESSION_LOCK:
                server.VOICE_SESSIONS.clear()

    def test_proxy_signature_binds_method_target_and_body(self) -> None:
        secret = "test-secret"
        timestamp = str(int(time.time()))
        body = b'{"voiceMinutes":1}'
        digest = hashlib.sha256(body).hexdigest()
        message = f"{timestamp}:POST:/api/policy/reserve:{digest}"
        signature = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
        header = f"{timestamp}:{signature}"

        self.assertTrue(proxy_auth.verify_proxy_request(header, method="POST", target="/api/policy/reserve", body=body, secret=secret))
        self.assertFalse(proxy_auth.verify_proxy_request(header, method="PUT", target="/api/policy/reserve", body=body, secret=secret))
        self.assertFalse(proxy_auth.verify_proxy_request(header, method="POST", target="/api/policy/reserve", body=b"tampered", secret=secret))

    def test_cloud_policy_fails_closed_without_authoritative_usage(self) -> None:
        config = server.default_config()
        config["modelRouting"]["providers"]["grok"]["enabled"] = True
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(server, "DATA_DIR", root), patch.object(server, "CONFIG_PATH", root / "config.json"), patch.object(server, "USAGE_PATH", root / "usage.json"):
                server._write_config(config)
                result = server.policy_check({"operation": "voice", "provider": "grok", "requestedMinutes": 1, "toolCalls": 0})
        self.assertFalse(result["allowed"])
        self.assertEqual(result["enforcement"], "fail-closed-cloud")
        self.assertEqual(result["usageSource"], "unavailable")

    def test_local_policy_can_admit_with_app_ledger(self) -> None:
        config = server.default_config()
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(server, "DATA_DIR", root), patch.object(server, "CONFIG_PATH", root / "config.json"), patch.object(server, "USAGE_PATH", root / "usage.json"):
                server._write_config(config)
                result = server.policy_check({"operation": "voice", "provider": "local", "requestedMinutes": 1, "toolCalls": 1})
        self.assertTrue(result["allowed"])
        self.assertEqual(result["usageSource"], "app-admission-ledger")

    def test_openrouter_credential_uses_reviewed_gateway_profile(self) -> None:
        payload = {
            "operationID": "00000000-0000-4000-8000-000000000001",
            "expectedRevision": "unconfigured",
            "model": "x-ai/grok-4.6",
            "voice": "eve",
            "instructions": "Be concise.",
            "enabled": False,
            "cloudProcessingAcknowledged": False,
            "allowToolProposals": False,
            "apiKey": "synthetic-provider-key-not-valid",
            "clearCredential": False,
        }
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(server, "DATA_DIR", root), patch.object(server, "CONFIG_PATH", root / "config.json"), patch.object(server, "_control_request", return_value=(200, {"response": {"providerID": "openrouter"}})) as request:
                status, body = server.save_voice_provider("openrouter", payload)
                config, _ = server._read_config()
        self.assertEqual(status, 200)
        self.assertTrue(body["ok"])
        self.assertTrue(body["appRoutingUpdated"])
        self.assertFalse(config["modelRouting"]["providers"]["openrouter"]["enabled"])
        self.assertEqual(config["modelRouting"]["providers"]["openrouter"]["allowedModels"], ["x-ai/grok-4.6"])
        request.assert_called_once_with("/control/v1/speech/providers/openrouter", method="PUT", payload=payload)
        self.assertNotIn(payload["apiKey"], str(body))

    def test_profile_save_reports_partial_commit_when_app_routing_write_fails(self) -> None:
        payload = {
            "operationID": "00000000-0000-4000-8000-000000000001",
            "expectedRevision": "unconfigured",
            "model": "x-ai/grok-4.6",
            "voice": "eve",
            "instructions": "Be concise.",
            "enabled": False,
            "cloudProcessingAcknowledged": False,
            "allowToolProposals": False,
            "apiKey": "synthetic-provider-key-not-valid",
            "clearCredential": False,
        }
        with TemporaryDirectory() as temp, \
                patch.object(server, "DATA_DIR", Path(temp)), \
                patch.object(server, "CONFIG_PATH", Path(temp) / "config.json"), \
                patch.object(server, "_control_request", return_value=(200, {"response": {"providerID": "openrouter"}})), \
                patch.object(server, "_write_config", side_effect=OSError("disk full")):
            status, body = server.save_voice_provider("openrouter", payload)
        self.assertEqual(status, 409)
        self.assertFalse(body["ok"])
        self.assertTrue(body["credentialForwarded"])
        self.assertFalse(body["appRoutingUpdated"])
        self.assertIn("do not resubmit", body["reason"])
        self.assertNotIn(payload["apiKey"], str(body))

    def test_control_readback_redacts_credentials_recursively(self) -> None:
        redacted = server._redact_remote({
            "apiKey": "secret-value",
            "token": "bearer-value",
            "nested": {"authorization": "secret-header", "state": "ready"},
        })
        self.assertNotIn("apiKey", redacted)
        self.assertNotIn("token", redacted)
        self.assertNotIn("authorization", redacted["nested"])
        self.assertEqual(redacted["nested"]["state"], "ready")

    def test_xai_handoff_fails_closed_without_gateway_bearer(self) -> None:
        config = server.default_config()
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(server, "DATA_DIR", root), patch.object(server, "CONFIG_PATH", root / "config.json"), patch.object(server, "USAGE_PATH", root / "usage.json"), patch.dict(os.environ, {"AGENT_GATEWAY_TOKEN": ""}), patch.object(server.credential_store, "get_agent_gateway_token", return_value=""):
                server._write_config(config)
                status, body = server.save_voice_provider("xai", {
                    "operationID": "00000000-0000-4000-8000-000000000001",
                    "expectedRevision": "unconfigured",
                    "model": "grok-voice-think-fast-2.0",
                    "voice": "eve",
                    "instructions": "receipt-bound",
                    "enabled": False,
                    "cloudProcessingAcknowledged": False,
                    "allowToolProposals": False,
                    "apiKey": "placeholder-provider-key",
                })
        self.assertEqual(status, 503)
        self.assertFalse(body["ok"])
        self.assertNotIn("apiKey", body)
        self.assertNotIn("placeholder-provider-key", str(body))

    def test_config_rejects_invalid_quiet_hours(self) -> None:
        config = server.default_config()
        config["voice"]["quietHoursStart"] = "25:99"
        with self.assertRaisesRegex(ValueError, "24-hour HH:MM"):
            server.validate_config(config)

    def test_deprecated_xai_model_cannot_be_enabled(self) -> None:
        status, body = server.save_voice_provider("xai", {
            "operationID": "00000000-0000-4000-8000-000000000001",
            "expectedRevision": "unconfigured",
            "model": "grok-voice-think-fast-1.0",
            "voice": "eve",
            "instructions": "receipt-bound",
            "enabled": True,
            "cloudProcessingAcknowledged": True,
            "allowToolProposals": False,
            "apiKey": "placeholder-provider-key",
        })
        self.assertEqual(status, 409)
        self.assertFalse(body["ok"])
        self.assertIn("deprecated", body["reason"])

    def test_xai_model_is_validated_before_credential_handoff(self) -> None:
        status, body = server.save_voice_provider("xai", {
            "operationID": "00000000-0000-4000-8000-000000000001",
            "expectedRevision": "unconfigured",
            "model": "not-a-grok-model",
            "voice": "eve",
            "instructions": "receipt-bound",
            "enabled": False,
            "cloudProcessingAcknowledged": False,
            "allowToolProposals": False,
            "apiKey": "placeholder-provider-key",
        })
        self.assertEqual(status, 400)
        self.assertFalse(body["ok"])
        self.assertNotIn("placeholder-provider-key", str(body))


if __name__ == "__main__":
    unittest.main()
