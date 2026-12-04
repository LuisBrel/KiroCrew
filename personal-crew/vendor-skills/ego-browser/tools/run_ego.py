"""Run one ego-browser script under a hard wall-clock cap.

Usage:
  python3 tools/run_ego.py [--timeout SECONDS] [--helpers] [--idempotent --retries N] <<'EOF'
  ...JavaScript for `ego-browser nodejs`...
  EOF
  python3 tools/run_ego.py [...] --file script.mjs

The script goes to `ego-browser nodejs` on stdin; its stdout and stderr are passed
through and its exit code is returned. When the cap fires, the whole process group
is killed and this exits 124 (`ego_timeout`).

Retries are off by default. `--retries N` (at most 2) is accepted only together with
`--idempotent`, which the caller passes only for a script that reads or navigates:
never one that types, submits, posts, sends, pays or deletes. Even then, an attempt
is retried only when it failed with a dropped or refused connection (TRANSIENT
below), after a 2 s then 4 s backoff, and every attempt shares the one --timeout
budget. A timeout is never retried: snapshot first (SKILL.md section 3).

`--helpers` puts local helpers, built only from references/api.md calls, in front
of the script:
  reuseOrGoto(page, url, options)  navigates only when the Page is not already at url

Exit codes: the script's own; 124 ego_timeout; 75 ego_transient (connection still
failing after the retries); 78 ego_not_installed (or EGO_BROWSER_BIN unusable);
2 bad_args. Every non-zero exit ends with one stderr line:
  run_ego: {"attempts": 1, "code": "ego_timeout", "exit": 124, ...}
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preflight_ego_browser import EX_NOT_USABLE, locate_binary  # noqa: E402

DEFAULT_TIMEOUT = 120.0
MAX_TIMEOUT = 600.0
MAX_RETRIES = 2
BACKOFF = (2.0, 4.0)
EX_TIMEOUT = 124
EX_TRANSIENT = 75
EX_USAGE = 2
# Node.js / WebSocket connection failures: the script never reached, or lost, the
# browser. Nothing else counts as transient.
TRANSIENT = re.compile(r"ECONNREFUSED|ECONNRESET|EPIPE|socket hang up|WebSocket is not open"
                       r"|connect ENOENT")
HELPERS = """\
// run_ego.py --helpers (Personal Crew, local): built only from references/api.md calls.
async function reuseOrGoto(page, url, options = {}) {
  const want = new URL(url).href;
  if ((await page.url()) === want) return { reused: true, url: want };
  await page.goto(want, { timeout: 30_000, ...options });
  return { reused: false, url: await page.url() };
}
"""


def _kill_tree(proc: subprocess.Popen) -> None:
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except (ProcessLookupError, PermissionError, OSError):
        pass


def report(code: str, exit_code: int, **fields) -> int:
    print("run_ego: " + json.dumps({"code": code, "exit": exit_code, **fields}, sort_keys=True),
          file=sys.stderr)
    return exit_code


def _write(stream, text) -> None:
    if text:
        stream.write(text if isinstance(text, str) else text.decode("utf-8", "replace"))
        stream.flush()


def attempt(binary: str, script: str, budget: float) -> tuple[str, int, str]:
    """One run. Returns (outcome, exit_code, combined_output); outcome is ok|failed|timeout."""
    lease_arg = os.environ.get("PERSONAL_CREW_YOUTUBE_LEASE_FD")
    lease_opts = {}
    if lease_arg is not None:
        if os.name != "posix" or not lease_arg.isdecimal() or int(lease_arg) < 3:
            raise RuntimeError("Invalid inherited YouTube move lease")
        os.fstat(int(lease_arg))
        lease_opts["pass_fds"] = (int(lease_arg),)
    proc = subprocess.Popen([binary, "nodejs"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, start_new_session=(os.name == "posix"), **lease_opts)
    try:
        out, err = proc.communicate(script, timeout=budget)
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        try:
            out, err = proc.communicate(timeout=10)
        except (subprocess.TimeoutExpired, ValueError, OSError):
            out, err = "", ""
        _write(sys.stdout, out)
        _write(sys.stderr, err)
        return "timeout", EX_TIMEOUT, f"{out or ''}{err or ''}"
    _write(sys.stdout, out)
    _write(sys.stderr, err)
    code = proc.returncode
    return ("ok" if code == 0 else "failed"), code, f"{out or ''}{err or ''}"


def main(argv: list[str] | None = None, sleep=time.sleep, clock=time.monotonic) -> int:
    parser = argparse.ArgumentParser(description="Run one ego-browser script under a hard cap.")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT,
                        help=f"wall-clock cap in seconds for all attempts (default {DEFAULT_TIMEOUT:.0f}, "
                             f"max {MAX_TIMEOUT:.0f})")
    parser.add_argument("--file", help="read the script from this file instead of stdin")
    parser.add_argument("--helpers", action="store_true", help="prepend reuseOrGoto() and friends")
    parser.add_argument("--idempotent", action="store_true",
                        help="the script only reads or navigates; required for --retries")
    parser.add_argument("--retries", type=int, default=0,
                        help=f"retries on a dropped connection, 0-{MAX_RETRIES} (needs --idempotent)")
    args = parser.parse_args(argv)
    if not 0 < args.timeout <= MAX_TIMEOUT:
        return report("bad_args", EX_USAGE, detail=f"--timeout must be in (0, {MAX_TIMEOUT:.0f}]")
    if not 0 <= args.retries <= MAX_RETRIES:
        return report("bad_args", EX_USAGE, detail=f"--retries must be 0-{MAX_RETRIES}")
    if args.retries and not args.idempotent:
        return report("bad_args", EX_USAGE,
                      detail="--retries needs --idempotent; never retry a script that submits or posts")
    script = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
    if not script.strip():
        return report("bad_args", EX_USAGE, detail="empty script")
    if args.helpers:
        script = HELPERS + "\n" + script

    binary, problem = locate_binary()
    if not binary:
        return report("ego_not_installed", EX_NOT_USABLE,
                      detail=(problem or "ego-browser is not installed") +
                      "; run tools/preflight_ego_browser.py and see references/install.md")

    deadline = clock() + args.timeout
    attempts = 0
    while True:
        attempts += 1
        remaining = deadline - clock()
        if remaining <= 0:
            print(f"ego_timeout: the {args.timeout:.0f} s budget ran out before attempt {attempts}.",
                  file=sys.stderr)
            return report("ego_timeout", EX_TIMEOUT, attempts=attempts - 1, timeout_s=args.timeout)
        outcome, code, output = attempt(binary, script, remaining)
        if outcome == "ok":
            return 0
        if outcome == "timeout":
            print(f"ego_timeout: the script ran past {args.timeout:.0f} s and was killed. "
                  "Snapshot in a new bounded run before deciding on a retry.", file=sys.stderr)
            return report("ego_timeout", EX_TIMEOUT, attempts=attempts, timeout_s=args.timeout)
        match = TRANSIENT.search(output)
        if not match:
            return report("script_failed", code, attempts=attempts)
        if attempts > args.retries:
            return report("ego_transient", EX_TRANSIENT, attempts=attempts, error=match.group(0),
                          script_exit=code)
        pause = min(BACKOFF[min(attempts - 1, len(BACKOFF) - 1)], max(0.0, deadline - clock()))
        print(f"run_ego: retry {attempts}/{args.retries} after {match.group(0)} (backoff {pause:.0f} s)",
              file=sys.stderr)
        sleep(pause)


if __name__ == "__main__":
    sys.exit(main())
