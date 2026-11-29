#!/usr/bin/env python3
"""AI Research Bench KiroCrew Gateway Backend (Python 3.12 stdlib only).

Plane 1 runs inside KiroCrew's Python 3.12 runtime, serves all disk-backed
views directly from the consolidated engine without requiring an external
daemon, verifies gateway HMAC signatures on every route except ``/health``,
and bridges live MLX compute to the on-demand Plane 2 worker on 127.0.0.1:8437.
"""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import engine_reader
import mlx_worker_bridge
import pipeline_orchestrator
import proxy_auth
from runtime_config import RuntimeConfig, load_config

MAX_BODY_BYTES = 256 * 1024
CFG: RuntimeConfig = load_config()


class Handler(BaseHTTPRequestHandler):
    server_version = "AIResearchBenchGateway/0.2"

    def log_message(self, format: str, *args: object) -> None:
        return

    def _json(self, code: int, payload: Any) -> None:
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _signed(self, body: bytes) -> bool:
        return proxy_auth.verify_proxy_request(
            self.headers.get(proxy_auth.HEADER, ""),
            method=self.command,
            target=self.path,
            body=body,
        )

    def _read_body(self) -> tuple[bytes, dict[str, Any] | None]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._json(400, {"error": "invalid Content-Length"})
            return b"", None
        if length < 0 or length > MAX_BODY_BYTES:
            self._json(413, {"error": "request body too large"})
            return b"", None
        raw = self.rfile.read(length) if length else b""
        try:
            parsed = json.loads((raw or b"{}").decode("utf-8"))
        except (ValueError, UnicodeError):
            self._json(400, {"error": "invalid JSON"})
            return b"", None
        if not isinstance(parsed, dict):
            self._json(400, {"error": "JSON object required"})
            return b"", None
        return raw, parsed

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        route = parsed.path[4:] if parsed.path.startswith("/api/") else parsed.path
        qs = parse_qs(parsed.query)

        if route == "/health":
            self._json(
                200,
                {
                    "status": "ok",
                    "ok": True,
                    "app": "ai-research-bench",
                    "engine_root_exists": CFG.engine_root.is_dir(),
                    "worker": mlx_worker_bridge.worker_status(CFG, timeout=0.6),
                },
            )
            return

        if not self._signed(b""):
            self._json(401, {"error": "signed gateway request required"})
            return

        if route == "/fusion/status":
            self._json(200, engine_reader.read_fusion_status(CFG))
            return

        if route == "/fusion/harkness/studio_state":
            code, res = pipeline_orchestrator.fetch_harkness_studio_state(CFG)
            self._json(code, res)
            return

        if route == "/fusion/harkness/sessions":
            code, res = pipeline_orchestrator.fetch_harkness_studio_state(CFG)
            self._json(code, res)
            return

        if route.startswith("/fusion/harkness/sessions/"):
            sid = route[len("/fusion/harkness/sessions/") :]
            code, res = pipeline_orchestrator.get_harkness_session(CFG, sid)
            self._json(code, res)
            return

        if route == "/fusion/receipts":
            track = qs.get("track", [None])[0]
            try:
                limit = int(qs.get("limit", ["50"])[0])
                offset = int(qs.get("offset", ["0"])[0])
                result = engine_reader.read_fusion_receipts(CFG, track=track, limit=limit, offset=offset)
            except ValueError:
                self._json(400, {"error": "limit and offset must be non-negative integers"})
            else:
                self._json(200, result)
            return

        if route == "/fusion/adapters":
            self._json(200, engine_reader.read_fusion_adapters(CFG))
            return

        if route == "/fusion/vault":
            self._json(200, engine_reader.read_fusion_vault(CFG))
            return

        if route == "/fusion/doc":
            source = qs.get("source", [""])[0]
            rel_path = (qs.get("rel_path") or qs.get("path") or [""])[0]
            redacted = qs.get("redacted", [""])[0] == "1"
            code, payload = engine_reader.read_fusion_doc(CFG, source, rel_path, redacted=redacted)
            self._json(code, payload)
            return

        if route == "/fusion/harness_storage":
            self._json(200, engine_reader.read_harness_storage(CFG))
            return

        if route in ("/overview", "/status", "/state"):
            proj = (qs.get("project") or [None])[0]
            worker = mlx_worker_bridge.worker_status(CFG, timeout=0.8)
            self._json(200, engine_reader.read_overview(CFG, worker, project=proj))
            return

        if route == "/projects":
            self._json(200, {"active_project": engine_reader.get_active_project(CFG), "projects": engine_reader.list_projects(CFG)})
            return

        if route == "/runs":
            try:
                limit = int((qs.get("limit") or ["50"])[0])
            except ValueError:
                self._json(400, {"error": "limit must be an integer"})
                return
            self._json(200, engine_reader.read_runs(CFG, limit=limit))
            return

        if route.startswith("/runs/"):
            run_id = route[len("/runs/") :]
            detail = engine_reader.read_run_detail(CFG, run_id)
            self._json(200 if detail else 404, detail or {"error": "run not found"})
            return

        if route in ("/benchmarks/comparison", "/benchmarks_comparison"):
            proj = (qs.get("project") or [None])[0]
            self._json(200, engine_reader.read_benchmarks_comparison(CFG, project=proj))
            return

        if route in ("/benchmarks/15", "/benchmarks_15", "/benchmarks/suites"):
            self._json(200, engine_reader.read_benchmarks_15())
            return

        if route in ("/benchmarks/traces", "/benchmark_traces"):
            suite = (qs.get("suite") or [""])[0]
            try:
                limit = int((qs.get("limit") or ["40"])[0])
            except ValueError:
                self._json(400, {"error": "limit must be an integer"})
                return
            self._json(200, engine_reader.read_benchmark_traces(CFG, suite=suite, limit=limit))
            return

        if route == "/models":
            self._json(200, engine_reader.read_models(CFG))
            return

        if route in ("/library", "/reports"):
            self._json(200, engine_reader.read_library(CFG))
            return

        if route == "/reports/content":
            rel_path = (qs.get("path") or [""])[0]
            code, payload = engine_reader.read_report_content(CFG, rel_path)
            self._json(code, payload)
            return

        if route == "/pelican":
            self._json(200, engine_reader.read_pelican(CFG))
            return

        if route == "/showcase":
            self._json(200, engine_reader.read_showcase(CFG))
            return

        if route == "/storage/breakdown":
            self._json(200, engine_reader.read_storage_breakdown(CFG))
            return

        if route == "/logs":
            proj = (qs.get("project") or [None])[0]
            try:
                limit = int((qs.get("limit") or ["80"])[0])
            except ValueError:
                self._json(400, {"error": "limit must be an integer"})
                return
            self._json(200, engine_reader.read_logs(CFG, project=proj, limit=limit))
            return

        if route == "/worker/status":
            self._json(200, mlx_worker_bridge.worker_status(CFG, timeout=1.5))
            return

        if route == "/diagnostics":
            self._json(
                200,
                {
                    "app_root": str(CFG.app_root),
                    "data_dir": str(CFG.data_dir),
                    "engine_root": str(CFG.engine_root),
                    "engine_root_exists": CFG.engine_root.is_dir(),
                    "mlx_python": str(CFG.mlx_python) if CFG.mlx_python else None,
                    "mlx_python_exists": bool(CFG.mlx_python and CFG.mlx_python.is_file()),
                    "base_model_path": str(CFG.base_model_path) if CFG.base_model_path else None,
                    "base_model_exists": bool(CFG.base_model_path and CFG.base_model_path.exists()),
                    "worker_host": CFG.worker_host,
                    "worker_port": CFG.worker_port,
                    "worker": mlx_worker_bridge.worker_status(CFG, timeout=0.8),
                    "config_source": CFG.config_source,
                },
            )
            return

        self._json(404, {"error": f"not found: {route}"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        route = parsed.path[4:] if parsed.path.startswith("/api/") else parsed.path

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._json(400, {"error": "invalid Content-Length"})
            return
        if length < 0 or length > MAX_BODY_BYTES:
            self._json(413, {"error": "request body too large"})
            return
        raw = self.rfile.read(length) if length else b""

        if not self._signed(raw):
            self._json(401, {"error": "signed gateway request required"})
            return

        try:
            payload = json.loads((raw or b"{}").decode("utf-8"))
        except (ValueError, UnicodeError):
            self._json(400, {"error": "invalid JSON"})
            return
        if not isinstance(payload, dict):
            self._json(400, {"error": "JSON object required"})
            return

        if route == "/preflight/safetensors":
            code, res = mlx_worker_bridge.proxy_json(CFG, "POST", "/api/preflight/safetensors", payload)
            self._json(code, res)
            return

        if route == "/fusion/lease/release":
            code, res = engine_reader.release_fusion_lease(CFG, payload.get("confirm_stale"))
            self._json(code, res)
            return

        if route == "/fusion/local_models/unload_idle":
            if payload.get("confirm_idle") is not True:
                self._json(400, {"error": "confirm_idle must be True"})
                return
            try:
                result = engine_reader.unload_idle_omlx_routes(confirm_idle=True)
            except engine_reader.LocalModelsUnavailable:
                self._json(503, {"error": "local_models_unavailable"})
            else:
                self._json(200, result)
            return

        if route in ("/select_project", "/projects/select"):
            proj = str(payload.get("project_id") or payload.get("project") or "proto")
            chosen = engine_reader.set_active_project(CFG, proj)
            if mlx_worker_bridge.worker_status(CFG, timeout=0.5)["state"] == "online":
                mlx_worker_bridge.proxy_json(CFG, "POST", "/api/action/select_project", {"project_id": chosen}, timeout=3.0)
            self._json(200, {"ok": True, "active_project": chosen})
            return

        if route in ("/worker/start", "/start_cockpit"):
            res = mlx_worker_bridge.start_worker(CFG)
            self._json(200 if res.get("ok") else 503, res)
            return

        if route == "/worker/stop":
            self._json(200, mlx_worker_bridge.stop_worker(CFG))
            return

        if route == "/storage/prune":
            targets = payload.get("targets") or ["caches"]
            if not isinstance(targets, list):
                self._json(400, {"error": "targets must be a list"})
                return
            dry_run = bool(payload.get("dry_run", True))
            try:
                self._json(200, engine_reader.prune_storage(CFG, [str(t) for t in targets], dry_run=dry_run))
            except ValueError as exc:
                self._json(400, {"error": str(exc)})
            return

        if route in ("/mlx/spectrum", "/simulate_steering"):
            code, res = mlx_worker_bridge.proxy_json(CFG, "POST", "/api/action/simulate_steering", payload, timeout=30.0)
            self._json(code, res)
            return

        if route in ("/benchmarks/run", "/run_benchmark"):
            code, res = mlx_worker_bridge.proxy_json(CFG, "POST", "/api/action/run_benchmark", payload, timeout=120.0)
            self._json(code, res)
            return

        if route in ("/swarm/start", "/start_swarm"):
            code, res = mlx_worker_bridge.proxy_json(CFG, "POST", "/api/jimmy/start", payload, timeout=15.0)
            self._json(code, res)
            return

        if route in ("/swarm/stop", "/stop_swarm"):
            code, res = mlx_worker_bridge.proxy_json(CFG, "POST", "/api/jimmy/stop", payload, timeout=15.0)
            self._json(code, res)
            return

        if route == "/fusion/harkness/command":
            code, res = pipeline_orchestrator.run_harkness_cli(
                CFG,
                str(payload.get("command") or ""),
                payload.get("experiment_id"),
                mode=payload.get("mode"),
                prompt=payload.get("prompt"),
                model=payload.get("model"),
                effort=payload.get("effort"),
                agent_mode=payload.get("agent_mode"),
                session_id=payload.get("session_id"),
            )
            self._json(code, res)
            return

        if route == "/fusion/harkness/sessions":
            code, res = pipeline_orchestrator.create_harkness_session(CFG)
            self._json(code, res)
            return

        if route == "/fusion/pipeline/briefs":
            code, res = pipeline_orchestrator.generate_briefs(CFG)
            self._json(code, res)
            return

        if route == "/fusion/pipeline/notebook/sync":
            code, res = pipeline_orchestrator.sync_notebook(CFG)
            self._json(code, res)
            return

        if route == "/fusion/pipeline/notebook/ask":
            code, res = pipeline_orchestrator.ask_notebook(
                CFG, str(payload.get("question") or ""), payload.get("experiment_id")
            )
            self._json(code, res)
            return

        if route == "/fusion/pipeline/offload":
            code, res = pipeline_orchestrator.scan_or_offload_heavy(
                CFG, dry_run=bool(payload.get("dry_run", True))
            )
            self._json(code, res)
            return

        if route == "/fusion/pipeline/hydrate":
            code, res = pipeline_orchestrator.hydrate_heavy(CFG, str(payload.get("tombstone_path") or ""))
            self._json(code, res)
            return

        if route == "/fusion/pipeline/audit":
            code, res = pipeline_orchestrator.build_gemini_audit_pack(CFG, payload.get("experiment_id"))
            self._json(code, res)
            return

        if route == "/fusion/pipeline/export":
            code, res = pipeline_orchestrator.stage_export(
                CFG,
                target=str(payload.get("target") or "hf"),
                experiment_id=payload.get("experiment_id"),
                rel_path=payload.get("rel_path"),
            )
            self._json(code, res)
            return

        self._json(404, {"error": f"not found: {route}"})


def main() -> None:
    port = int(os.environ.get("PORT") or os.environ.get("KIROCREW_APP_PORT") or "9135")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"ai-research-bench gateway listening on 127.0.0.1:{server.server_port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
