#!/usr/bin/env python3
"""Call the local KiroCrew dashboard API safely.

Two host facts this exists to encode (learned 2026-09-28):

1. The gateway binds **IPv4 loopback only** (`127.0.0.1:<port>`), while `localhost`
   resolves to IPv6 `::1` first. `curl http://localhost:5476/...` therefore fails
   intermittently with an empty reply / HTTP 000. This helper only ever dials
   `127.0.0.1` and refuses any other host, so it can neither hit that mismatch nor
   widen the bind off loopback.
2. Dashboard tokens are effectively single-use: a second request with the same
   token gets `403`. So the helper fetches a **fresh token per invocation** and
   makes exactly **one** request. Call it once per request.

Usage:
    python3 tools/dashboard_api.py GET /api/agents
    python3 tools/dashboard_api.py GET /api/chat/folders
    python3 tools/dashboard_api.py POST /api/chat/folders --body '{"name":"X"}'

Exit codes: 0 ok · 2 usage/config error · 3 could not obtain a token ·
            4 the API refused (prints the status and body).
"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HOST = "127.0.0.1"  # never 'localhost': the gateway does not bind ::1
DEFAULT_PORT = 5476
MACOS_BUNDLE_BIN = Path(
    "/Applications/KiroCrew.app/Contents/Resources/backend-dist/kirocrew-backend/bin/kirocrew"
)


def kirocrew_binary() -> Path:
    """$KIROCREW_BIN, else the macOS app bundle when present, else `kirocrew` on PATH."""
    configured = os.environ.get("KIROCREW_BIN", "").strip()
    if configured:
        return Path(configured).expanduser()
    if MACOS_BUNDLE_BIN.is_file():
        return MACOS_BUNDLE_BIN
    found = shutil.which("kirocrew")
    return Path(found) if found else MACOS_BUNDLE_BIN


KIROCREW_BIN = kirocrew_binary()
TOKEN_RE = re.compile(r"token=([A-Za-z0-9._\-]+)")


def fresh_token(binary: Path) -> str:
    """One token per call — a reused token is refused with 403."""
    if not binary.is_file():
        print(f"kirocrew binary not found: {binary} (set KIROCREW_BIN)", file=sys.stderr)
        raise SystemExit(2)
    try:
        proc = subprocess.run([str(binary), "token"], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=30)
    except subprocess.TimeoutExpired:
        print("`kirocrew token` did not answer within 30 s", file=sys.stderr)
        raise SystemExit(3)
    match = TOKEN_RE.search(proc.stdout or "")
    if not match:
        detail = f" (exit {proc.returncode})" if proc.returncode else ""
        print(f"could not obtain a dashboard token{detail} (run `kirocrew token` by hand)", file=sys.stderr)
        raise SystemExit(3)
    return match.group(1)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("method", choices=["GET", "POST", "PATCH", "DELETE"])
    ap.add_argument("path", help="API path, e.g. /api/agents")
    ap.add_argument("--body", help="JSON request body")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--timeout", type=float, default=30.0)
    args = ap.parse_args()

    if not args.path.startswith("/api/") or ".." in urllib.parse.unquote(args.path.split("?", 1)[0]).split("/"):
        print("refusing a non-API path; expected /api/... with no '..' segment", file=sys.stderr)
        return 2

    token = fresh_token(KIROCREW_BIN)
    sep = "&" if "?" in args.path else "?"
    url = f"http://{HOST}:{args.port}{args.path}{sep}token={token}"
    if args.body:
        try:
            json.loads(args.body)
        except ValueError as exc:
            print(f"--body is not valid JSON: {exc}", file=sys.stderr)
            return 2
    data = args.body.encode("utf-8") if args.body else None
    req = urllib.request.Request(url, method=args.method, data=data)
    if data:
        req.add_header("Content-Type", "application/json")

    try:
        # No proxy, ever: HTTP(S)_PROXY would otherwise receive the token-bearing URL.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=args.timeout) as resp:
            payload = resp.read()
            status = resp.status
    except urllib.error.HTTPError as exc:
        print(f"HTTP {exc.code} {exc.reason}", file=sys.stderr)
        print(exc.read().decode(errors="replace")[:2000], file=sys.stderr)
        return 4
    except urllib.error.URLError as exc:
        print(f"could not reach {HOST}:{args.port} — {exc.reason}", file=sys.stderr)
        print("(is the gateway running? never use 'localhost'; it resolves to ::1)",
              file=sys.stderr)
        return 4
    except (http.client.HTTPException, OSError) as exc:
        # An empty reply or a read timeout is not wrapped in URLError by urllib.
        print(f"no usable reply from {HOST}:{args.port} — {exc!r}", file=sys.stderr)
        return 4

    try:
        print(json.dumps(json.loads(payload), indent=2))
    except (ValueError, TypeError):
        sys.stdout.write(payload.decode(errors="replace"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
