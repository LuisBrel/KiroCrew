"""Start and monitor one app-owned briefing run from the dashboard.

The brief engine is deliberately invoked as a separate process. A live run does
network I/O and may take minutes, so the dashboard request only starts it and
polls a small state file; it never waits inside the gateway request.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .core import PanelError, atomic_write, lock_for, resolve_inside
from .status import brief_index

STATE = "data/briefing/brief-run.json"
LOG = "data/briefing/brief-run.log"
SLOTS = ("morning", "afternoon", "night")
MAX_RUNTIME_SECONDS = 60 * 60
LOG_TAIL_BYTES = 6000


def current_slot(now: datetime | None = None) -> str:
    hour = (now or datetime.now().astimezone()).hour
    if hour < 12:
        return "morning"
    if hour < 18:
        return "afternoon"
    return "night"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _as_epoch(value: str | None) -> float:
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return 0.0


class BriefRunner:
    """One serialized brief process plus its durable status record."""

    def __init__(self, root: Path):
        self.root = root
        self.state_path = root / STATE
        self.log_path = root / LOG
        self._proc: subprocess.Popen | None = None
        self._timer: threading.Timer | None = None

    def _read(self) -> dict:
        if self.state_path.is_symlink():
            raise PanelError("run_state", "The brief-run state cannot be a link.", 409)
        if not self.state_path.is_file():
            return {"status": "idle", "message": "Ready to run a fresh brief."}
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise PanelError("run_state", "The last brief-run state cannot be read.", 500) from exc
        if not isinstance(data, dict):
            raise PanelError("run_state", "The last brief-run state is invalid.", 500)
        return data

    def _write(self, state: dict) -> None:
        path = resolve_inside(self.root, tuple(STATE.split("/")))
        data = json.dumps(state, indent=2, ensure_ascii=False).encode("utf-8") + b"\n"
        atomic_write(self.root, path, data)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass

    def _tail(self) -> str:
        try:
            path = resolve_inside(self.root, tuple(LOG.split("/")))
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            with os.fdopen(fd, "rb") as fh:
                fh.seek(0, os.SEEK_END)
                size = fh.tell()
                fh.seek(max(0, size - LOG_TAIL_BYTES))
                return fh.read().decode("utf-8", "replace")
        except OSError:
            return ""

    def _public(self, state: dict) -> dict:
        out = dict(state)
        out["log_tail"] = self._tail()[-LOG_TAIL_BYTES:]
        if state.get("status") == "running":
            started = _as_epoch(state.get("started_at"))
            out["elapsed_seconds"] = max(0, int(time.time() - started)) if started else None
        return out

    @staticmethod
    def _pid_alive(pid) -> bool:
        if not isinstance(pid, int) or pid <= 0:
            return False
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True

    @staticmethod
    def _process_identity(pid) -> str | None:
        """A PID start token; unlike the command line, it survives sh executing Python."""
        if not isinstance(pid, int) or pid <= 0:
            return None
        try:
            result = subprocess.run(
                ["/bin/ps", "-p", str(pid), "-o", "lstart="],
                capture_output=True, text=True, timeout=3, check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        token = result.stdout.strip()
        return token if result.returncode == 0 and token else None

    def _process_matches(self, state: dict) -> bool:
        token = state.get("process_identity")
        return bool(token) and self._process_identity(state.get("pid")) == token

    def _fresh_brief(self, started_at: str | None, slot: str | None, *, expected_file: str | None = None) -> dict | None:
        started = _as_epoch(started_at)
        # A fresh report must belong to this bounded run window. Without the
        # upper bound, an abandoned `running` record from days ago can claim a
        # newer report from a separate Research cron when status is recovered.
        deadline = started + MAX_RUNTIME_SECONDS if started else 0.0
        index_slot = "personal-crew-radar" if slot == "Personal Crew Radar" else slot
        for item in brief_index(self.root):
            if (not item.get("file", "").startswith("data/briefs/")
                    or (expected_file is not None and item.get("file") != expected_file)
                    or item.get("slot") != index_slot
                    or _as_epoch(item.get("at")) < max(0, started - 2)):
                continue
            try:
                payload = json.loads((self.root / item["file"]).read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, ValueError):
                continue
            if not isinstance(payload, dict) or payload.get("slot") != slot:
                continue
            generated = _as_epoch(payload.get("generated_at"))
            if generated >= max(0, started - 2) and generated <= deadline + 2:
                return item
        return None

    def _radar_receipt_file(self) -> str | None:
        """Accept only the successful research runner's structured output."""
        for line in reversed(self._tail().splitlines()):
            try:
                result = json.loads(line)
            except ValueError:
                continue
            if not isinstance(result, dict):
                continue
            if (result.get("schema_version") == 1 and result.get("lane") == "research"
                    and result.get("status") == "success" and result.get("ok") is True
                    and isinstance(result.get("file"), str)
                    and result["file"].startswith("data/briefs/")):
                return result["file"]
            return None
        return None

    def _kill_timed_out(self, proc: subprocess.Popen) -> None:
        try:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
        except (OSError, ProcessLookupError):
            pass

    def _finish(self, state: dict, returncode: int | None, *, recovered: bool = False) -> dict:
        state = dict(state)
        state["finished_at"] = _utc_now()
        radar = state.get("mode") == "radar_research"
        receipt_file = self._radar_receipt_file() if radar else None
        fresh = (self._fresh_brief(state.get("started_at"), state.get("slot"), expected_file=receipt_file)
                 if not radar or receipt_file else None)
        if fresh:
            state["brief_file"] = fresh["file"]
        if returncode == 0 and fresh:
            state["status"] = "completed"
            state["message"] = "A fresh brief was saved. Refreshing the reader."
        elif returncode == 78:
            state["status"] = "failed"
            state["message"] = "The briefing runtime is not ready. Install or repair it, then retry."
        elif recovered and fresh:
            state["status"] = "completed"
            state["message"] = "The brief finished while the gateway was restarting."
        elif recovered:
            state["status"] = "failed"
            state["message"] = "The run ended while the gateway was restarting and saved no new brief."
        elif returncode == 0:
            state["status"] = "failed"
            state["message"] = "The runner exited successfully but did not save a new brief."
        else:
            state["status"] = "failed"
            state["message"] = f"The brief failed (exit {returncode}). Technical output is below."
        state["exit_code"] = returncode
        return state

    def status(self) -> dict:
        with lock_for(self.state_path):
            state = self._read()
            if state.get("status") not in ("starting", "running"):
                return self._public(state)
            pid = state.get("pid")
            if self._proc is not None and getattr(self._proc, "pid", None) == pid:
                code = self._proc.poll()
                if code is None:
                    if time.time() - _as_epoch(state.get("started_at")) > MAX_RUNTIME_SECONDS:
                        self._kill_timed_out(self._proc)
                        state = self._finish(state, -signal.SIGTERM)
                        state["message"] = "The brief exceeded the 60-minute safety limit and was stopped."
                        self._write(state)
                    return self._public(state)
                state = self._finish(state, code)
                if code == -signal.SIGTERM and time.time() - _as_epoch(state.get("started_at")) >= MAX_RUNTIME_SECONDS:
                    state["message"] = "The brief exceeded the 60-minute safety limit and was stopped."
                self._write(state)
                return self._public(state)

            if self._pid_alive(pid):
                if time.time() - _as_epoch(state.get("started_at")) > MAX_RUNTIME_SECONDS:
                    matched = self._process_matches(state)
                    if matched:
                        try:
                            os.killpg(pid, signal.SIGTERM)
                        except (OSError, ProcessLookupError):
                            pass
                    state = dict(state)
                    state.update(status="failed", finished_at=_utc_now(), exit_code=None,
                                 message="The run exceeded the 60-minute safety limit and was stopped." if matched
                                 else "The run exceeded the 60-minute safety limit; its process could not be verified.")
                    self._write(state)
                    return self._public(state)
                return self._public(state)
            state = self._finish(state, None, recovered=True)
            self._write(state)
            return self._public(state)

    def start(self, slot: str | None = None) -> dict:
        slot = str(slot or current_slot()).strip().lower()
        radar = slot == "radar-research"
        if slot not in SLOTS and not radar:
            raise PanelError("bad_slot", "Choose morning, afternoon, night or Radar research.", 400)
        launcher = self.root / "scripts" / "personal_python.sh"
        script = (self.root / "crons" / "personal_crew_radar.py" if radar else
                  self.root / "skills" / "briefing" / "scripts" / "run_brief.py")
        if not launcher.is_file() or not script.is_file():
            raise PanelError("runner_missing", "The briefing launcher or runner is missing.", 409)

        with lock_for(self.state_path):
            previous = self._read()
            if self._pid_alive(previous.get("pid")):
                if self._process_matches(previous) or not previous.get("process_identity"):
                    raise PanelError("run_in_progress", "A brief process is still running or finishing.", 409)
            if previous.get("status") in ("starting", "running"):
                previous = self._finish(previous, None, recovered=True)
                self._write(previous)

            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            resolve_inside(self.root, tuple(LOG.split("/")))
            state = {
                "status": "starting",
                "run_id": uuid.uuid4().hex,
                "slot": "Personal Crew Radar" if radar else slot,
                "mode": "radar_research" if radar else "brief",
                "started_at": _utc_now(),
                "finished_at": None,
                "pid": None,
                "process_identity": None,
                "exit_code": None,
                "brief_file": None,
                "message": "Starting the brief runner.",
            }
            self._write(state)
            env = os.environ.copy()
            if radar:
                env["PERSONAL_CREW_APP_ROOT"] = str(self.root)
                env["RUN_LIVE"] = "0"
                runtime = Path("/opt/homebrew/bin/python3.13")
                if not env.get("KIROCREW_RUNTIME_PYTHON") and runtime.is_file():
                    env["KIROCREW_RUNTIME_PYTHON"] = str(runtime)
            elif not env.get("KIROCREW_RUNTIME_PYTHON") and sys.version_info >= (3, 11):
                env["KIROCREW_RUNTIME_PYTHON"] = sys.executable
            env["PYTHONUNBUFFERED"] = "1"
            try:
                log_path = resolve_inside(self.root, tuple(LOG.split("/")))
                fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o600)
                try:
                    os.fchmod(fd, 0o600)
                except OSError:
                    pass
                with os.fdopen(fd, "wb") as output:
                    command = ([sys.executable, str(script), "--lane", "research", "--scheduled"] if radar
                               else ["/bin/sh", str(launcher), str(script), slot])
                    proc = subprocess.Popen(
                        command,
                        cwd=str(self.root),
                        env=env,
                        stdin=subprocess.DEVNULL,
                        stdout=output,
                        stderr=subprocess.STDOUT,
                        start_new_session=True,
                        close_fds=True,
                    )
            except OSError as exc:
                state.update(status="failed", finished_at=_utc_now(),
                             message=f"The brief runner could not start: {exc}")
                self._write(state)
                raise PanelError("runner_failed", state["message"], 500) from exc
            try:
                os.chmod(self.log_path, 0o600)
            except OSError:
                pass
            state.update(status="running", pid=proc.pid,
                         process_identity=self._process_identity(proc.pid),
                         message="Running the reviewed Radar research lane." if radar
                                 else "Fetching configured sources and composing the brief.")
            try:
                self._write(state)
            except Exception:
                self._kill_timed_out(proc)
                raise
            self._proc = proc
            if self._timer:
                self._timer.cancel()
            self._timer = threading.Timer(MAX_RUNTIME_SECONDS, self._kill_timed_out, args=(proc,))
            self._timer.daemon = True
            self._timer.start()
            return self._public(state)
