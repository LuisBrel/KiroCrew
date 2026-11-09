from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
KIROCREW_ROOT = os.environ.get("KIROCREW_ROOT")
if KIROCREW_ROOT and str(Path(KIROCREW_ROOT) / "src") not in sys.path:
    sys.path.insert(0, str(Path(KIROCREW_ROOT) / "src"))
else:
    default_kc = Path.home() / "Desktop" / "KiroCrew" / "src"
    if default_kc.exists() and str(default_kc) not in sys.path:
        sys.path.insert(0, str(default_kc))

from kiro_crew.apps.proxy_auth import raw_request_target, verify_proxy_request

APP_ID = os.environ.get("KIROCREW_APP_ID", "bender-bench")
PORT = int(os.environ.get("KIROCREW_APP_PORT", "9135"))
PROXY_SECRET = os.environ.get("KIROCREW_APP_PROXY_SECRET", "")
BENDER_BENCH_ROOT = Path(
    os.environ.get(
        "BENDER_BENCH_ROOT",
        str(Path.home() / "Desktop" / "Research AI" / "bender-bench"),
    )
)
BENDER_COCKPIT_URL = os.environ.get("BENDER_COCKPIT_URL", "http://127.0.0.1:8420").rstrip("/")


def _cockpit_request(
    path: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    timeout: float = 15.0,
) -> tuple[int, Any, str]:
    """Performs a loopback HTTP request to the local Bender-Bench Cockpit daemon."""
    url = f"{BENDER_COCKPIT_URL}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Host": "127.0.0.1:8420",
        "Accept": "application/json, text/html",
        "X-KiroCrew-Proxy": "bender-bench",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = resp.headers.get("Content-Type", "application/json")
            raw = resp.read().decode("utf-8", errors="replace")
            if "application/json" in ctype:
                return resp.status, json.loads(raw), ctype
            return resp.status, raw, ctype
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(raw), "application/json"
        except Exception:
            return exc.code, {"error": raw}, "application/json"
    except Exception as exc:
        return 503, {"error": f"Cockpit unreachable at {BENDER_COCKPIT_URL}: {exc}"}, "application/json"


def _ensure_cockpit_started() -> dict[str, Any]:
    """Starts the local Bender-Bench Cockpit daemon on 127.0.0.1:8420 if not running."""
    code, data, _ = _cockpit_request("/api/status", timeout=2.0)
    if code == 200:
        return {"ok": True, "status": "already_running", "cockpit": data}

    env = os.environ.copy()
    env["PYTHONPATH"] = str(BENDER_BENCH_ROOT / "src")
    subprocess.Popen(
        [sys.executable, "-m", "bender_bench.cli", "cockpit", "start"],
        cwd=str(BENDER_BENCH_ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return {"ok": True, "status": "starting", "url": BENDER_COCKPIT_URL}


def _collect_unified_status() -> dict[str, Any]:
    """Aggregates live status, project state, logs, and reports from 127.0.0.1:8420."""
    code_s, sys_status, _ = _cockpit_request("/api/status", timeout=3.0)
    if code_s != 200:
        return {
            "ok": False,
            "cockpit_online": False,
            "cockpit_url": BENDER_COCKPIT_URL,
            "error": sys_status.get("error", "Cockpit daemon offline"),
        }

    _, proj_state, _ = _cockpit_request("/api/project_state", timeout=3.0)
    _, jimmy_status, _ = _cockpit_request("/api/jimmy/status", timeout=3.0)
    _, logs_data, _ = _cockpit_request("/api/jimmy/logs?lines=60", timeout=3.0)
    _, reports_data, _ = _cockpit_request("/api/reports", timeout=3.0)

    return {
        "ok": True,
        "cockpit_online": True,
        "cockpit_url": BENDER_COCKPIT_URL,
        "system": sys_status if isinstance(sys_status, dict) else {},
        "project_state": proj_state if isinstance(proj_state, dict) else {},
        "live_swarm": jimmy_status if isinstance(jimmy_status, dict) else {},
        "logs": (logs_data.get("logs", []) if isinstance(logs_data, dict) else []),
        "reports": (reports_data.get("reports", [])[:25] if isinstance(reports_data, dict) else []),
    }


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, code: int, html: str) -> None:
        raw = html.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _verify(self, body: bytes = b"") -> bool:
        target = raw_request_target(self.path)
        headers = {key: value for key, value in self.headers.items()}
        if not verify_proxy_request(
            method=self.command,
            path=target,
            body=body,
            headers=headers,
            secret=PROXY_SECRET,
            expected_app_id=APP_ID,
        ):
            self._send(403, {"error": "invalid KiroCrew proxy signature"})
            return False
        return True

    def do_GET(self) -> None:
        if not self._verify():
            return
        path = self.path.split("?", 1)[0]
        if path == "/health":
            code, _, _ = _cockpit_request("/api/status", timeout=2.0)
            self._send(
                200,
                {
                    "ok": True,
                    "app": APP_ID,
                    "cockpit_online": code == 200,
                    "cockpit_url": BENDER_COCKPIT_URL,
                },
            )
            return
        if path in ("/status", "/state"):
            self._send(200, _collect_unified_status())
            return
        if path == "/cockpit":
            code, html, ctype = _cockpit_request("/", timeout=5.0)
            if isinstance(html, str):
                self._send_html(code, html)
            else:
                self._send(code, html)
            return
        self._send(404, {"error": "not found"})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length else b"{}"
        if not self._verify(body):
            return
        try:
            payload = json.loads(body.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            self._send(400, {"error": "invalid json"})
            return

        path = self.path.split("?", 1)[0]
        if path == "/start_cockpit":
            self._send(200, _ensure_cockpit_started())
            return
        if path == "/select_project":
            code, res, _ = _cockpit_request("/api/action/select_project", method="POST", payload=payload)
            self._send(code, res if isinstance(res, dict) else {"result": res})
            return
        if path == "/simulate_steering":
            code, res, _ = _cockpit_request("/api/action/simulate_steering", method="POST", payload=payload)
            self._send(code, res if isinstance(res, dict) else {"result": res})
            return
        if path == "/run_benchmark":
            code, res, _ = _cockpit_request("/api/action/run_benchmark", method="POST", payload=payload, timeout=120.0)
            self._send(code, res if isinstance(res, dict) else {"result": res})
            return
        if path == "/start_swarm":
            code, res, _ = _cockpit_request("/api/jimmy/start", method="POST", payload=payload)
            self._send(code, res if isinstance(res, dict) else {"result": res})
            return
        if path == "/stop_swarm":
            code, res, _ = _cockpit_request("/api/jimmy/stop", method="POST", payload=payload)
            self._send(code, res if isinstance(res, dict) else {"result": res})
            return
        self._send(404, {"error": "not found"})

    def log_message(self, format: str, *args: object) -> None:
        return


if __name__ == "__main__":
    HTTPServer = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    HTTPServer.serve_forever()
