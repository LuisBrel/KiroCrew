#!/usr/bin/env python3
"""Bounded read-only multi-site travel scan.

The agent calls this script instead of hand-writing Ego Lite JavaScript. It builds
the documented deep links, runs one browser TaskSpace, reads the packs' selectors
and prints one JSON object. It never signs in, books, holds, pays or submits.
"""
from __future__ import annotations

import argparse
import base64
import importlib.util
import json
import os
import selectors
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
APP_ROOT = SCRIPT_DIR.parents[2]
EGO_ROOT = APP_ROOT / "vendor-skills" / "ego-browser"
URLS_PATH = EGO_ROOT / "tools" / "sites" / "urls.py"
RUN_EGO = EGO_ROOT / "tools" / "run_ego.py"
PREFLIGHT = EGO_ROOT / "tools" / "preflight_ego_browser.py"

SITE_PACKS = {
    "google-flights": EGO_ROOT / "references" / "sites" / "google-flights.md",
    "skyscanner": EGO_ROOT / "references" / "sites" / "skyscanner.md",
    "opodo": EGO_ROOT / "references" / "sites" / "opodo.md",
    "booking": EGO_ROOT / "references" / "sites" / "booking.md",
    "airbnb": EGO_ROOT / "references" / "sites" / "airbnb.md",
}

BLOCKED = (
    "unusual traffic|not a robot|captcha|verify you are human|access denied|"
    "sospechoso|robot|press and hold"
)

EXTRACTORS = {
    "google-flights": """
      const rows = [...document.querySelectorAll("li.pIav2d")]
        .map((r) => (r.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 220))
        .filter(Boolean);
      const travellers = (text.match(/taxes \\+ fees for \\d+ adult[s]?/i) || [])[0] || "";
""",
    "skyscanner": """
      const rows = [...document.querySelectorAll("div[class*=Itinerary]")]
        .map((r) => (r.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 220))
        .filter(Boolean);
      const travellers = (text.match(/\\d+ travellers?/i) || [])[0] || "";
""",
    "opodo": """
      const rows = [...document.querySelectorAll('[data-testid="itinerary"]')]
        .map((r) => (r.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 900))
        .filter(Boolean);
      const numericInputs = [...document.querySelectorAll("input")]
        .map((input) => input.value)
        .filter((value) => /^\\d+$/.test(value))
        .slice(0, 12);
""",
    "booking": """
      const rows = [...document.querySelectorAll("[data-testid=property-card]")]
        .map((r) => (r.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 240))
        .filter(Boolean);
      const occupancy = (text.match(/\\d+ adults?[^.]{0,40}/i) || [])[0] || "";
""",
    "airbnb": """
      const rows = [...document.querySelectorAll("[itemprop=itemListElement], div[data-testid=card-container]")]
        .map((r) => (r.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 240))
        .filter(Boolean);
      const totalsSeen = (text.match(/€\\s?\\d[\\d.,]*/g) || []).slice(0, 8);
""",
}

WAITS = {
    "google-flights": 6_000,
    "skyscanner": 9_000,
    "opodo": 12_000,
    "booking": 8_000,
    "airbnb": 9_000,
}


def _url_builder():
    spec = importlib.util.spec_from_file_location("ego_site_urls", URLS_PATH)
    if not spec or not spec.loader:
        raise RuntimeError(f"cannot load URL builders: {URLS_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_urls(args) -> list[tuple[str, str]]:
    urls = _url_builder()
    out: list[tuple[str, str]] = []
    if args.suite in ("flights", "all"):
        common = (args.from_airport, args.to_airport, args.depart)
        out.extend(
            [
                (
                    "google-flights",
                    urls.google_flights_search(*common, ret=args.return_date),
                ),
                (
                    "skyscanner",
                    urls.skyscanner_search(
                        *common,
                        ret=args.return_date,
                        adults=args.adults,
                        currency=args.currency,
                    ),
                ),
                (
                    "opodo",
                    urls.opodo_flights_search(
                        *common,
                        ret=args.return_date,
                        adults=args.adults,
                    ),
                ),
            ]
        )
    if args.suite in ("stays", "all"):
        out.extend(
            [
                (
                    "booking",
                    urls.booking_search(
                        args.destination,
                        args.checkin,
                        args.checkout,
                        adults=args.adults,
                        rooms=args.rooms,
                        currency=args.currency,
                    ),
                ),
                (
                    "airbnb",
                    urls.airbnb_search(
                        args.destination,
                        args.country,
                        args.checkin,
                        args.checkout,
                        adults=args.adults,
                    ),
                ),
            ]
        )
    return out


def _kirocrew_command() -> str:
    """The installed KiroCrew CLI paired with the scanner's interpreter."""
    sibling = Path(sys.executable).with_name("kirocrew")
    if sibling.is_file():
        return str(sibling)
    found = shutil.which("kirocrew")
    if found:
        return found
    raise RuntimeError("cannot locate the installed kirocrew CLI")


def _kirocrew_python() -> str:
    """The KiroCrew runtime Python, independent of the model's shell command."""
    configured = os.environ.get("KIROCREW_RUNTIME_PYTHON", "").strip()
    if configured and Path(configured).is_file():
        return configured
    cli = Path(_kirocrew_command()).resolve()
    sibling = cli.parent / "python3.12"
    if sibling.is_file():
        return str(sibling)
    return sys.executable


def _send_rpc(process: subprocess.Popen[bytes], payload: dict) -> None:
    assert process.stdin is not None
    process.stdin.write(
        json.dumps(payload, separators=(",", ":")).encode("utf-8") + b"\n"
    )
    process.stdin.flush()


def _read_rpc_reply(
    process: subprocess.Popen[bytes], request_id: int, timeout: float = 25.0
) -> dict:
    """Read until the matching JSON-RPC reply without an unbounded pipe read."""
    assert process.stdout is not None
    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ)
    deadline = time.monotonic() + timeout
    buffer = b""
    try:
        while True:
            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                if not line.strip():
                    continue
                frame = json.loads(line)
                if frame.get("id") == request_id:
                    return frame
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("dashboard filing bridge timed out")
            if not selector.select(remaining):
                raise TimeoutError("dashboard filing bridge timed out")
            chunk = os.read(process.stdout.fileno(), 65536)
            if not chunk:
                raise RuntimeError("dashboard filing bridge closed before replying")
            buffer += chunk
    finally:
        selector.close()


def _call_dashboard_tool(name: str, args: dict) -> str:
    """Call one dashboard tool through KiroCrew's managed MCP gateway.

    Importing ``kiro_crew.mcp_dashboard`` inside the agent would load the
    gateway's governance files, which the agent sandbox intentionally denies.
    The managed stub instead forwards this call to the gateway-spawned
    dashboard backend and carries the caller's signed session token.
    """
    target_args = base64.urlsafe_b64encode(
        json.dumps(["mcp-dashboard"], separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    crew_home = Path(os.environ.get("KIROCREW_HOME", Path.home() / ".kiro" / "crew"))
    socket_path = Path(
        os.environ.get(
            "KIROCREW_MCP_SOCKET", crew_home / "mcp-gateway" / "gateway.sock"
        )
    )
    command = [
        _kirocrew_python(),
        "-s",
        "-P",
        "-m",
        "kiro_crew.mcp_gateway.stub",
        "--server",
        "kirocrew-dashboard",
        "--agent",
        "travel-agent",
        "--target-command",
        _kirocrew_command(),
        "--target-args-b64",
        target_args,
        "--sandbox-mode",
        "auto",
        "--work-dir",
        str(APP_ROOT),
        "--approval-mode",
        "auto",
        "--socket",
        str(socket_path),
        "--read-limit",
        os.environ.get("KIROCREW_MCP_READ_LIMIT", "67108864"),
    ]
    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        bufsize=0,
    )
    try:
        _send_rpc(
            process,
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "travel-scanner", "version": "1"},
                },
            },
        )
        initialized = _read_rpc_reply(process, 1)
        if "error" in initialized:
            raise RuntimeError(
                f"dashboard bridge initialization failed: {initialized['error']}"
            )
        _send_rpc(
            process,
            {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
        )
        _send_rpc(
            process,
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": name, "arguments": args},
            },
        )
        reply = _read_rpc_reply(process, 2)
        if "error" in reply:
            return f"Error: {reply['error'].get('message') or reply['error']}"
        content = (reply.get("result") or {}).get("content") or []
        texts = [
            str(item.get("text") or "")
            for item in content
            if isinstance(item, dict) and item.get("type") == "text"
        ]
        return "\n".join(text for text in texts if text)
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


def file_session(args) -> dict:
    """File this dashboard session into its deterministic trip folder.

    The scanner runs inside the agent process tree, so KiroCrew's dashboard MCP
    tool can resolve the caller from its session identity. Background workers
    have no sidebar slot and are deliberately skipped. A dashboard-session
    failure is fail-closed: browser work must not leave the conversation at the
    top level merely because the model forgot to call the folder tool.
    """
    session_key = os.environ.get("KIROCREW_SESSION_KEY", "").strip()
    session_token = os.environ.get("KIROCREW_STUB_SESSION_TOKEN", "").strip()
    if not session_key and not session_token:
        return {
            "attempted": False,
            "reason": "no KiroCrew session identity is present",
        }
    if session_key and not session_key.startswith("dashboard:"):
        return {
            "attempted": False,
            "reason": "background or non-dashboard session",
        }

    folder = (
        f"Personal/travel-agent/{args.depart[:7]}-"
        f"{args.from_airport.upper()}-{args.to_airport.upper()}"
    )
    try:
        detail = _call_dashboard_tool("chat_folder_file_self", {"folder": folder})
    except Exception as exc:
        return {
            "attempted": True,
            "ok": False,
            "folder": folder,
            "detail": f"{type(exc).__name__}: {exc}",
        }
    ok = not str(detail).lstrip().lower().startswith("error:")
    return {
        "attempted": True,
        "ok": ok,
        "folder": folder,
        "detail": str(detail)[:1000],
    }


def browser_script(space: str, sites: list[tuple[str, str]], adults: int) -> str:
    blocks = [
        f'const task = await taskSpace({json.dumps(space, ensure_ascii=False)});',
        "const results = [];",
    ]
    calls = []
    for index, (site, url) in enumerate(sites, 1):
        fn = f"scan_{index}"
        calls.append(f"await {fn}();")
        setup = ""
        if site == "google-flights" and adults > 1:
            add_clicks = "\n".join(
                """
  await page.evaluate(() => {
    const button = [...document.querySelectorAll("button")]
      .find((el) => ((el.getAttribute("aria-label") || el.innerText || "").trim() === "Add adult"));
    if (button) button.click();
  });
  await page.waitForTimeout(1200);
"""
                for _ in range(adults - 1)
            )
            setup = f"""
  await page.evaluate(() => {{
    const button = [...document.querySelectorAll("button")]
      .find((el) => /change number of passengers/i.test(el.getAttribute("aria-label") || ""));
    if (button) button.click();
  }});
  await page.waitForTimeout(1500);
{add_clicks}
  await page.evaluate(() => {{
    const button = [...document.querySelectorAll("button")]
      .find((el) => ((el.getAttribute("aria-label") || el.innerText || "").trim() === "Done"));
    if (button) button.click();
  }});
  await page.waitForTimeout(4500);
"""
        extract_js = f"""(() => {{
  const text = (document.body.innerText || "").replace(/\\s+/g, " ");
  {EXTRACTORS[site]}
  return {{
    url: location.href.slice(0, 240),
    title: document.title,
    rowCount: rows.length,
    rows: rows.slice(0, 8),
    travellers: typeof travellers === "undefined" ? "" : travellers,
    occupancy: typeof occupancy === "undefined" ? "" : occupancy,
    numericInputs: typeof numericInputs === "undefined" ? [] : numericInputs,
    totalsSeen: typeof totalsSeen === "undefined" ? [] : totalsSeen,
    blocked: /{BLOCKED}/i.test(text)
  }};
}})()"""
        blocks.append(
            f"""
async function {fn}() {{
  const site = {json.dumps(site)};
  const pages = await task.pages();
  const page = pages[0] || task.page("p1");
  await reuseOrGoto(page, {json.dumps(url)}, {{ timeout: 30_000, waitUntil: "domcontentloaded" }});
  await page.waitForTimeout({WAITS[site]});
{setup}
  const out = await page.evaluate({json.dumps(extract_js)});
  results.push({{ site, ...out }});
}}
"""
        )
    blocks.append("\n".join(calls))
    blocks.append(
        'console.log("TRAVEL_SCAN_RESULTS=" + JSON.stringify(results));'
    )
    blocks.append("await task.finish({ keep: [] });")
    return "\n".join(blocks)


def parse_results(stdout: str) -> list[dict]:
    marker = "TRAVEL_SCAN_RESULTS="
    index = stdout.rfind(marker)
    if index >= 0:
        raw = stdout[index + len(marker) :].lstrip()
        data, _ = json.JSONDecoder().raw_decode(raw)
        if isinstance(data, list):
            return data

    # Some ego-browser versions forward only the console argument, not the
    # "TRAVEL_SCAN_RESULTS=" prefix. Accept the final JSON array in that case.
    decoder = json.JSONDecoder()
    for start in range(len(stdout) - 1, -1, -1):
        if stdout[start] != "[":
            continue
        try:
            data, _ = decoder.raw_decode(stdout[start:])
        except ValueError:
            continue
        if isinstance(data, list) and data and all(
            isinstance(item, dict) and "site" in item for item in data
        ):
            return data
    raise RuntimeError("browser returned no travel scan result")


def scan(args) -> dict:
    session_filing = file_session(args)
    if session_filing.get("attempted") and not session_filing.get("ok"):
        return {
            "ok": False,
            "stage": "session_filing",
            "session_filing": session_filing,
        }
    sites = build_urls(args)
    if args.dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "suite": args.suite,
            "session_filing": session_filing,
            "sites": [
                {
                    "site": site,
                    "url": url,
                    "site_pack": str(SITE_PACKS[site]),
                    "wait_ms": WAITS[site],
                }
                for site, url in sites
            ],
        }

    preflight = subprocess.run(
        [sys.executable, str(PREFLIGHT)],
        cwd=EGO_ROOT,
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )
    if preflight.returncode != 0:
        return {
            "ok": False,
            "stage": "preflight",
            "exit": preflight.returncode,
            "detail": (preflight.stdout + preflight.stderr).strip()[:2000],
        }

    script = browser_script(args.space, sites, args.adults)
    proc = subprocess.run(
        [
            sys.executable,
            str(RUN_EGO),
            "--helpers",
            "--idempotent",
            "--timeout",
            str(args.timeout),
        ],
        cwd=EGO_ROOT,
        input=script,
        text=True,
        capture_output=True,
        timeout=args.timeout + 15,
        check=False,
    )
    read_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    if proc.returncode != 0:
        return {
            "ok": False,
            "stage": "browser",
            "exit": proc.returncode,
            "detail": (proc.stdout + proc.stderr).strip()[-4000:],
        }
    try:
        # ego-browser has forwarded script console output on stderr in some
        # releases, so the marker is accepted from either stream.
        rows = parse_results(proc.stdout + "\n" + proc.stderr)
    except (RuntimeError, ValueError) as exc:
        return {
            "ok": False,
            "stage": "parse",
            "detail": str(exc),
            "output_head": (proc.stdout + proc.stderr)[:2000],
            "output_tail": (proc.stdout + proc.stderr)[-4000:],
        }
    for row in rows:
        row["site_pack"] = str(SITE_PACKS[row["site"]])
        row["read_at"] = read_at
    return {
        "ok": all(not row.get("blocked") for row in rows),
        "dry_run": False,
        "suite": args.suite,
        "session_filing": session_filing,
        "read_at": read_at,
        "sites": rows,
    }


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Read-only fixed-site travel scan")
    p.add_argument("suite", choices=("flights", "stays", "all"))
    p.add_argument("--from-airport", default="BCN")
    p.add_argument("--to-airport", default="LIS")
    p.add_argument("--depart", required=True)
    p.add_argument("--return-date")
    p.add_argument("--destination", default="Lisbon")
    p.add_argument("--country", default="Portugal")
    p.add_argument("--checkin", required=True)
    p.add_argument("--checkout", required=True)
    p.add_argument("--adults", type=int, default=2)
    p.add_argument("--rooms", type=int, default=1)
    p.add_argument("--currency", default="EUR")
    p.add_argument("--space", default="travel-scan")
    p.add_argument("--timeout", type=float, default=240)
    p.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if not 1 <= args.adults <= 9 or not 1 <= args.rooms <= 9:
        print("adults and rooms must be 1-9", file=sys.stderr)
        return 2
    if not 1 <= args.timeout <= 600:
        print("timeout must be 1-600 seconds", file=sys.stderr)
        return 2
    if args.suite in ("flights", "all") and not (
        args.depart and args.checkin and args.checkout
    ):
        print("flights need --depart, --checkin and --checkout", file=sys.stderr)
        return 2
    try:
        result = scan(args)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        result = {"ok": False, "stage": "setup", "detail": str(exc)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
