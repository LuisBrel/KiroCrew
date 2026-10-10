#!/usr/bin/env python3
"""Run read-only static checks for the Agentic Voice Crew Bridge package.

This verifier intentionally does not import the backend, start a process, make
an HTTP request, inspect environment variables, install the app, or contact a
Gateway. A green result proves package/static contracts only. Live gates are
always reported separately as blocked or not run.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any


LIVE_GATES = (
    (
        "kirocrew_gateway_target",
        "BLOCKED",
        "No target Gateway was selected or read back; this check did not start one.",
    ),
    (
        "app_kit_registration_and_enablement",
        "BLOCKED",
        "App Kit install/registration/enablement was not performed.",
    ),
    (
        "gateway_proxy_backend_canary",
        "BLOCKED",
        "No Gateway-proxied backend health, valid signature, or invalid/stale signature canary was run.",
    ),
    (
        "effective_model_advertisement",
        "BLOCKED",
        "No live provider-qualified model list was read back from KiroCrew.",
    ),
    (
        "bounded_kirocrew_session_canary",
        "BLOCKED",
        "No bounded live KiroCrew session/turn was executed or receipt-confirmed.",
    ),
    (
        "agentic_voice_control_plane",
        "BLOCKED",
        "No authenticated Agentic Voice control-plane readback was attempted; no bearer was used.",
    ),
    (
        "voice_completion_and_failure_receipts",
        "BLOCKED",
        "No live voice completion, approval, failure, or proactive-notification receipt was observed.",
    ),
    (
        "physical_phone_output",
        "BLOCKED",
        "No approved physical-device or phone-output acceptance was performed.",
    ),
    (
        "authoritative_usage_and_cap_enforcement",
        "BLOCKED",
        "No authoritative provider/Agentic Voice usage receipt was connected; cost and global enforcement remain unavailable.",
    ),
)

CANDIDATE_SOURCE_FILES = (
    "app.json",
    "backend/server.py",
    "backend/proxy_auth.py",
    "backend/credential_store.py",
    "ui/src/App.tsx",
    "ui/src/SessionControl.tsx",
    "ui/dist/index.mjs",
    "ui/dist/session-control.mjs",
)


def _check(name: str, ok: bool, detail: str) -> dict[str, Any]:
    return {"name": name, "status": "PASS" if ok else "FAIL", "detail": detail}


def _read(root: Path, relative: str) -> str:
    return (root / relative).read_text(encoding="utf-8")


def _safe_relative(root: Path, relative: str) -> bool:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return False
    return not Path(relative).is_absolute() and ".." not in Path(relative).parts


def _candidate_source_readback(root: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    digest = hashlib.sha256()
    files: list[str] = []
    for relative in CANDIDATE_SOURCE_FILES:
        path = root / relative
        if not path.is_file():
            continue
        content = path.read_bytes()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(content).digest())
        files.append(relative)
    return {
        "version": manifest.get("version"),
        "sha256": digest.hexdigest(),
        "files": files,
        "complete": files == list(CANDIDATE_SOURCE_FILES),
    }


def _manifest_path_checks(root: Path, manifest: dict[str, Any]) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    paths: list[tuple[str, str]] = []

    ui = manifest.get("ui")
    if isinstance(ui, dict) and isinstance(ui.get("entry"), str):
        # ui.entry is UI-relative: the host resolves it under ui/ (every
        # shipping app writes "dist/index.mjs" -> ui/dist/index.mjs), so
        # prefix it exactly like the sessionControls entryPoints below.
        paths.append(("manifest.ui.entry", f"ui/{ui['entry']}"))
    backend = manifest.get("backend")
    if isinstance(backend, dict) and isinstance(backend.get("entryPoint"), str):
        paths.append(("manifest.backend.entryPoint", backend["entryPoint"]))
    skills = manifest.get("skills", [])
    if isinstance(skills, list):
        paths.extend(("manifest.skills[]", item) for item in skills if isinstance(item, str))
    controls = manifest.get("contributes", {}).get("sessionControls", [])
    if isinstance(controls, list):
        paths.extend(
            ("manifest.contributes.sessionControls[].entryPoint", f"ui/{item['entryPoint']}")
            for item in controls
            if isinstance(item, dict) and isinstance(item.get("entryPoint"), str)
        )

    for label, relative in paths:
        safe = _safe_relative(root, relative)
        exists = safe and (root / relative).exists()
        checks.append(
            _check(
                f"{label} path",
                safe and exists,
                relative if safe and exists else f"unsafe or missing package-relative path: {relative}",
            )
        )
    return checks


def _static_checks(root: Path) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    manifest_path = root / "app.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest_ok = isinstance(manifest, dict)
        checks.append(_check("app.json parses as an object", manifest_ok, "JSON parsed" if manifest_ok else "top level is not an object"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        checks.append(_check("app.json parses as an object", False, f"unreadable or invalid JSON: {type(exc).__name__}"))
        return checks

    checks.extend(_manifest_path_checks(root, manifest))
    checks.append(
        _check(
            "manifest identity",
            manifest.get("name") == "agentic-voice-crew-bridge" and bool(re.fullmatch(r"\d+\.\d+\.\d+", str(manifest.get("version", "")))),
            "expected package name and semver version" if manifest.get("name") == "agentic-voice-crew-bridge" else "unexpected package identity or version",
        )
    )
    candidate = _candidate_source_readback(root, manifest)
    contract = root / "docs/CANDIDATE_SOURCE_READBACK.md"
    checks.append(
        _check(
            "candidate source readback contract",
            candidate["complete"] and contract.is_file() and "unaccepted candidate" in contract.read_text(encoding="utf-8").lower(),
            f"v{candidate['version']} sha256 {candidate['sha256']}" if candidate["complete"] else "candidate source file missing",
        )
    )
    checks.append(
        _check(
            "manifest UI entry",
            manifest.get("ui", {}).get("entry") == "dist/index.mjs",
            "dist/index.mjs",
        )
    )

    required = (
        "README.md",
        "docs/ARCHITECTURE.md",
        "docs/VERIFICATION.md",
        "ui/src/App.tsx",
        "ui/src/SessionControl.tsx",
        "ui/dist/index.mjs",
        "ui/dist/session-control.mjs",
        "backend/server.py",
        "backend/proxy_auth.py",
        "backend/credential_store.py",
        "skills/voice-crew-operations/SKILL.md",
    )
    for relative in required:
        path = root / relative
        checks.append(_check(f"required file {relative}", path.is_file(), "present" if path.is_file() else "missing"))

    text_files = {
        relative: _read(root, relative)
        for relative in ("README.md", "docs/ARCHITECTURE.md", "docs/VERIFICATION.md", "ui/src/App.tsx", "ui/src/SessionControl.tsx", "backend/server.py", "backend/proxy_auth.py")
        if (root / relative).is_file()
    }
    markers = (
        ("UI uses host App SDK", "useAppApi", "ui/src/App.tsx"),
        ("UI subscribes to host events", "useAppEvents", "ui/src/App.tsx"),
        ("UI imports host SDK", "@kirocrew/app-sdk", "ui/src/App.tsx"),
        ("composer control uses host SDK", "useAppApi", "ui/src/SessionControl.tsx"),
        ("composer control uses native bounded loops", "/api/autonudge", "ui/src/SessionControl.tsx"),
        ("composer control has hard voice stop", "hardTimerRef", "ui/src/SessionControl.tsx"),
        ("backend verifies proxy signature", "verify_proxy_request", "backend/server.py"),
        ("backend binds proxy header", "X-KiroCrew-Proxy", "backend/server.py"),
        ("backend redacts remote data", "_redact_remote", "backend/server.py"),
        ("docs preserve unknown state", "unknown", "docs/ARCHITECTURE.md"),
        ("docs separate live gates", "BLOCKED", "docs/VERIFICATION.md"),
    )
    for label, marker, relative in markers:
        content = text_files.get(relative, "")
        checks.append(_check(label, marker in content, f"{relative} contains required contract marker"))

    for relative in ("backend/server.py", "backend/proxy_auth.py"):
        source = text_files.get(relative)
        if source is None:
            continue
        try:
            ast.parse(source, filename=relative)
        except SyntaxError as exc:
            checks.append(_check(f"Python syntax {relative}", False, f"syntax error at line {exc.lineno or '?'}"))
        else:
            checks.append(_check(f"Python syntax {relative}", True, "parsed in memory; no bytecode written"))

    verifier_source = Path(__file__).read_text(encoding="utf-8")
    verifier_tree = ast.parse(verifier_source, filename=str(Path(__file__)))
    forbidden_modules = {"subprocess", "socket", "urllib", "urllib.request", "requests", "httpx", "http", "http.client", "ssl"}
    imported_modules: set[str] = set()
    for node in ast.walk(verifier_tree):
        if isinstance(node, ast.Import):
            imported_modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module)
    found = sorted(name for name in imported_modules if name in forbidden_modules or any(name.startswith(f"{module}.") for module in forbidden_modules))
    checks.append(
        _check(
            "verifier remains offline and read-only",
            not found,
            "no process, network, or credential API references" if not found else "forbidden runtime reference present",
        )
    )
    return checks


def _report(root: Path, checks: list[dict[str, Any]], as_json: bool) -> int:
    failed = [item for item in checks if item["status"] == "FAIL"]
    try:
        manifest = json.loads((root / "app.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        manifest = {}  # already reported as a FAIL by the static checks
    payload = {
        "mode": "static-only",
        "package": root.name,
        "credential_access": "none",
        "services_started": False,
        "network_requests": False,
        "candidate_source_readback": _candidate_source_readback(root, manifest),
        "static_contract_checks": checks,
        "live_acceptance_gates": [
            {"name": name, "status": status, "reason": reason} for name, status, reason in LIVE_GATES
        ],
        "upstream_update": {
            "status": "NOT RUN",
            "reason": "No fetch, rebase, push, install, or canonical-checkout write is part of this verifier.",
        },
    }
    if as_json:
        print(json.dumps(payload, indent=2, sort_keys=False))
    else:
        passed = len(checks) - len(failed)
        print(f"STATIC: {passed} passed, {len(failed)} failed")
        for item in checks:
            print(f"{item['status']}: {item['name']} — {item['detail']}")
        print("LIVE ACCEPTANCE: not attempted")
        candidate = payload["candidate_source_readback"]
        print(f"CANDIDATE SOURCE: v{candidate['version']} sha256 {candidate['sha256']} ({len(candidate['files'])} files)")
        for name, status, reason in LIVE_GATES:
            print(f"{status}: {name} — {reason}")
        print(f"UPSTREAM/UPDATE: NOT RUN — {payload['upstream_update']['reason']}")
        print("SAFETY: no services started, no network requests, no credentials read")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="bridge package root")
    parser.add_argument("--json", action="store_true", dest="as_json", help="emit machine-readable output")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        print("FAIL: package root is not a directory", file=sys.stderr)
        return 2
    return _report(root, _static_checks(root), args.as_json)


if __name__ == "__main__":
    raise SystemExit(main())
