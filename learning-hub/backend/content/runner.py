"""Runs content jobs: offline child env, hard timeouts, receipts.

Every engine subprocess (say, ffmpeg, ffprobe, a TTS or image worker) goes
through ``run_command``: a hard timeout and a child environment with
``HF_HUB_OFFLINE=1`` and ``TRANSFORMERS_OFFLINE=1``, so a missing model file
fails instead of downloading. ``spawn`` starts one detached worker process per
job (``python -B -m content run <job_id>``); ``execute`` renders in-process and
records success or failure on the job -- a render failure never escapes it.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from . import config, jobs, registry
from .base import CANDIDATE_LABEL, ContentError, inside, now_iso

OFFLINE_ENV = {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}
BACKEND_DIR = Path(__file__).resolve().parents[1]


def child_env(extra=None) -> dict:
    env = dict(os.environ)
    env.update(OFFLINE_ENV)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if extra:
        env.update(extra)
    return env


def run_command(args, *, timeout, cwd=None):
    """One engine subprocess under the offline env. Returns CompletedProcess; raises ContentError."""
    args = [str(a) for a in args]
    name = Path(args[0]).name
    try:
        result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                timeout=timeout, env=child_env(), cwd=cwd, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise ContentError(f"{name} ran past its {timeout} s limit and was stopped") from None
    except OSError as exc:
        raise ContentError(f"Cannot start {name}: {exc.strerror or exc}") from None
    if result.returncode != 0:
        tail = (result.stderr or "").strip().splitlines()
        raise ContentError(f"{name} failed (rc={result.returncode}): "
                           + (tail[-1][:300] if tail else "no error output"))
    return result


def last_json(stdout, engine):
    """The last JSON line of a worker's stdout whose engine field matches."""
    found = None
    for line in (stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and row.get("engine") == engine:
                found = row
    if found is None:
        raise ContentError(f"The {engine} worker printed no summary")
    return found


def _check_outputs(directory: Path, outputs):
    if not isinstance(outputs, dict) or not outputs:
        raise ContentError("The backend reported no outputs")
    checked = {}
    for role, name in outputs.items():
        if not isinstance(role, str) or not isinstance(name, str) or "/" in name or "\\" in name:
            raise ContentError("Outputs must be plain file names inside the job folder")
        path = directory / name
        inside(directory, path)
        if not path.is_file() or path.is_symlink() or path.stat().st_size == 0:
            raise ContentError(f"Output {name} is missing or empty")
        checked[role] = name
    return checked


def execute(job_id) -> dict:
    """Render one queued job in this process and record the outcome on the job."""
    job = jobs.load(job_id)
    if job["status"] != "queued":
        return jobs.view(job)
    job["status"] = "running"
    jobs.save(job, "running")
    directory = jobs.job_dir(job["course_id"], job_id)
    try:
        spec = jobs.read_spec(job)
        backend = registry.get(job["backend"])
        names = _check_outputs(directory, backend.render(spec, directory))
        prefix = f"{job['course_id']}/{job_id}/"
        job["outputs"] = {role: prefix + name for role, name in names.items()}
        job["sha256"] = {role: jobs.sha256(directory / name) for role, name in names.items()}
        receipt = {"schema_version": 1, "job_id": job_id, "course_id": job["course_id"],
                   "backend": job["backend"], "kind": job.get("kind"), "script_id": job.get("script_id"),
                   "engine": spec.get("engine"), "created_at": job["created_at"], "completed_at": now_iso(),
                   "outputs": names, "sha256": job["sha256"], "review": "candidate",
                   "label": CANDIDATE_LABEL, "offline_env": dict(OFFLINE_ENV)}
        jobs.write_json(directory / "receipt.json", receipt)
        job["outputs"]["receipt"] = prefix + "receipt.json"
        job["status"], job["error"] = "completed", None
    except Exception as exc:  # recorded on the job; the caller polls job_status
        job["status"], job["error"] = "failed", str(exc)[:500] or type(exc).__name__
    jobs.save(job, job["status"])
    return jobs.view(job)


def spawn(job_id) -> None:
    """Start one detached worker process for *job_id*; its output goes to worker.log."""
    job = jobs.load(job_id)
    directory = jobs.job_dir(job["course_id"], job_id)
    options = {"start_new_session": True} if os.name == "posix" else \
        {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
    with open(directory / "worker.log", "ab") as log:
        subprocess.Popen([sys.executable, "-B", "-m", "content", "run", job_id], cwd=str(BACKEND_DIR),
                         env=child_env(), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                         close_fds=True, **options)


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2 or args[0] != "run":
        print("usage: python -m content run <job_id>", file=sys.stderr)
        return 2
    try:
        result = execute(args[1])
    except ContentError as exc:
        print(f"content-runner: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"job_id": result["job_id"], "status": result["status"]}))
    return 0 if result["status"] == "completed" else 1
