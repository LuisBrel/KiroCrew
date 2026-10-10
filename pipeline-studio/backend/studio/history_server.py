"""History page extension of the existing signed Studio API.

All existing routes, media preview, chunked export and proxy authentication are
inherited unchanged. This file adds only the bounded history helper operations.
Moved from Video Pipeline Studio 0.3.8 into Pipeline Studio 2.0.0 (backend/studio/);
only VERSION changed.
"""
from __future__ import annotations

import importlib.util
import os
import signal
import subprocess
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

_SPEC = importlib.util.spec_from_file_location(
    "video_studio_history_base", Path(__file__).with_name("server.py")
)
base = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = base
_SPEC.loader.exec_module(base)
VERSION = "2.2.0"
PUBLIC_SPEECH_ENV = {
    "VIDEO_PIPELINE_ALLOW_REMOTE_TTS",
    "VIDEO_PIPELINE_TTS_REMOTE_CHAR_BUDGET",
    "VIDEO_PIPELINE_TTS_REMOTE_REQUEST_BUDGET",
}


def _environment(*, cloud=False):
    environment = base._launch_environment(True) if cloud else base._helper_environment()
    # Existing operator permission and numeric instance limits only. Never
    # synthesize permission, raise a limit, or put a key in an API response.
    for key in PUBLIC_SPEECH_ENV:
        value = os.environ.get(key)
        if value is not None:
            if len(value) > 32 or not value.isdigit():
                raise base.ApiError(503, "configured speech permission/limit is invalid")
            environment[key] = value
    return environment


def _argv(action, payload, *, via_runner=False, run_id=None):
    if action not in {
        "catalog",
        "plan",
        "save",
        "check",
        "submit",
        "run",
        "fail-startup",
        "inspect",
    }:
        raise base.ApiError(400, "unknown history operation")
    root, python = base._configured_root(), base._configured_python()
    helper_path = root / "tools/history_workflow.py"
    if helper_path.is_symlink() or not helper_path.is_file():
        raise base.ApiError(503, "the configured pipeline lacks the history workflow helper")
    encoded = base.canonical_json(payload)
    if len(encoded.encode("utf-8")) > 96 * 1024:
        raise base.ApiError(413, "history helper request exceeds 96 KiB")
    args = [
        python,
        str(helper_path),
        action,
        "--root",
        str(root),
        "--payload",
        encoded,
        "--runtimes-json",
        base.canonical_json(base._configured_runtimes()),
    ]
    if run_id is not None:
        args += ["--run-id", run_id]
    if via_runner:
        args = [
            python,
            "tools/session_workspace.py",
            "run",
            "--session",
            base._configured_session(),
            "--",
            *args,
        ]
    return args, root


def invoke_history(action: str, payload: dict, *, via_runner=False, run_id=None) -> dict:
    args, root = _argv(action, payload, via_runner=via_runner, run_id=run_id)
    process = subprocess.Popen(
        args,
        cwd=root,
        env=_environment(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate(timeout=5)
        raise base.ApiError(
            504,
            "history helper timed out; completion is unknown, do not retry automatically",
        ) from None
    if max(len(stdout), len(stderr)) > base.MAX_HELPER_OUTPUT_BYTES:
        raise base.ApiError(502, "history helper output exceeded its bound")
    if process.returncode:
        # The helper returns a redacted JSON failure on stderr; the runner may
        # return its own receipt on stdout. Do not expose arbitrary process text.
        try:
            failure = base._parse_json_values(stderr)[0]
            message = failure.get("message", "History operation was rejected")
        except base.ApiError:
            message = "History operation or session admission failed"
        raise base.ApiError(409, message)
    values = base._parse_json_values(stdout)
    if via_runner:
        if (
            len(values) != 2
            or set(values[1]) != {"session_evidence", "returncode"}
            or values[1]["returncode"] != 0
        ):
            raise base.ApiError(502, "history session runner receipt is missing")
    elif len(values) != 1:
        raise base.ApiError(502, "ambiguous history helper response")
    return values[0]


def _record_runner_failure(run_id: str) -> None:
    try:
        invoke_history(
            "fail-startup",
            {"run_id": run_id},
            via_runner=True,
        )
    except (OSError, ValueError, RuntimeError, base.ApiError):
        # The persisted submission remains inspectable. Inspection will report a
        # dead pre-recipe submission as failed without inventing a workflow receipt.
        pass


def _monitor_history_process(run_id: str, process) -> None:
    try:
        returncode = process.wait()
    except (OSError, subprocess.SubprocessError):
        return
    if returncode:
        _record_runner_failure(run_id)


def launch_history(payload: dict) -> dict:
    if not isinstance(payload, dict) or set(payload) != {"operation", "launch_sha256"}:
        raise base.ApiError(400, "history launch requires the checked operation and its binding")
    prepared = invoke_history("check", payload["operation"])
    if prepared["launch_sha256"] != payload["launch_sha256"]:
        raise base.ApiError(409, "history draft/source/provider approval changed; check again")
    authority = prepared["authority"]
    remote = bool(
        authority["images"] or authority["video"] is not None or authority["speech"] is not None
    )
    environment = _environment(cloud=remote)
    run_id = uuid4().hex
    child = {
        "operation": payload["operation"],
        "run_id": run_id,
        "launch_sha256": prepared["launch_sha256"],
    }
    # First create an owned, bounded submission record through the existing
    # session writer. If this admission fails, no submitted run is returned.
    submitted = invoke_history("submit", child, via_runner=True, run_id=run_id)
    if submitted.get("run_id") != "studio:" + run_id or submitted.get("status") != "submission_pending":
        raise base.ApiError(502, "history submission record is incomplete")
    args, root = _argv("run", child, via_runner=True, run_id=run_id)
    try:
        process = subprocess.Popen(
            args,
            cwd=root,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError as error:
        _record_runner_failure(run_id)
        raise base.ApiError(503, "history runner could not be started; inspect the recorded run") from error
    try:
        threading.Thread(
            target=_monitor_history_process,
            args=(run_id, process),
            name="history-run-monitor-" + run_id[:8],
            daemon=True,
        ).start()
    except RuntimeError:
        # The child still owns the operation. Exact inspection can determine
        # whether its runner/helper remains active and must not auto-retry it.
        pass
    return {
        "run_id": "studio:" + run_id,
        "status": "submitted",
        "pid": process.pid,
        "launch_sha256": prepared["launch_sha256"],
        "production_approved": False,
    }


class Handler(base.Handler):
    def do_GET(self):  # noqa: N802
        route = self._route()
        if route == "/health":
            self._send_json(200, {"ok": True, "app": base.APP_NAME, "version": VERSION})
            return
        if not route.startswith("/studio/history/"):
            return super().do_GET()
        try:
            if not self._authorized(b""):
                raise base.ApiError(401, "invalid proxy signature")
            if route == "/studio/history/catalog":
                if urlsplit(self.path).query:
                    raise base.ApiError(400, "history catalog accepts no query parameters")
                response = invoke_history("catalog", {})
            elif route == "/studio/history/run":
                query = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
                if set(query) != {"run_id"} or len(query["run_id"]) != 1:
                    raise base.ApiError(400, "history run inspection requires one run_id")
                response = invoke_history("inspect", {"run_id": query["run_id"][0]})
            else:
                raise base.ApiError(404, "unknown history endpoint")
            self._send_json(200, response)
        except base.ApiError as error:
            self._send_error(error)
        except Exception:
            self._send_error(base.ApiError(500, "unexpected history backend failure"))

    def do_POST(self):  # noqa: N802
        route = self._route()
        if not route.startswith("/studio/history/"):
            return super().do_POST()
        try:
            body = self._read_body()
            if not self._authorized(body):
                raise base.ApiError(401, "invalid proxy signature")
            payload = self._json_object(body)
            if route == "/studio/history/start":
                response = launch_history(payload)
            else:
                action = {
                    "/studio/history/plan": "plan",
                    "/studio/history/save": "save",
                    "/studio/history/check": "check",
                }.get(route)
                if action is None:
                    raise base.ApiError(404, "unknown history endpoint")
                response = invoke_history(action, payload, via_runner=action == "save")
            self._send_json(200, response)
        except base.ApiError as error:
            self._send_error(error)
        except Exception:
            self._send_error(base.ApiError(500, "unexpected history backend failure"))


def main():
    value = os.environ.get("PORT", str(base.DEFAULT_PORT))
    if not value.isdigit() or not 1 <= int(value) <= 65535:
        raise SystemExit("PORT must be between 1 and 65535")
    server = ThreadingHTTPServer(("127.0.0.1", int(value)), Handler)
    print(
        f"[{base.APP_NAME}] history-enabled backend on 127.0.0.1:{server.server_address[1]}",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
