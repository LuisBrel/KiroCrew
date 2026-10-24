#!/usr/bin/env python3
"""Manage the app-owned Python runtime used by the briefing engine.

``check`` is offline and suitable for diagnostics. ``install`` is the one explicit
network operation: it uses the current Python's pip to build a versioned dependency
tree under this app's preserved ``data/.deps`` directory, then switches a relative
``current`` symlink atomically.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
MODULES = ("feedparser", "httpx", "yaml", "pydantic_settings")
IMPORTS = (
    "feedparser",
    "httpx",
    "yaml",
    "pydantic_settings",
    "pydantic",
    "pydantic_core",
    "anyio",
    "certifi",
    "h11",
    "httpcore",
    "idna",
    "dotenv",
    "annotated_types",
    "typing_extensions",
    "typing_inspection",
)


def _private_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.chmod(0o700)


def _secure_tree(root: Path) -> None:
    for path in root.rglob("*"):
        try:
            path.chmod(0o700 if path.is_dir() else 0o600)
        except OSError:
            pass


def _requirements(app_root: Path) -> Path:
    return app_root / "scripts" / "requirements-briefing.lock"


def _deps_root(app_root: Path) -> Path:
    return app_root / "data" / ".deps" / "briefing"


def _digest(requirements: Path) -> str:
    return hashlib.sha256(requirements.read_bytes()).hexdigest()


def _pins(requirements: Path) -> dict[str, str]:
    pins = {}
    for raw in requirements.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "==" not in line:
            raise ValueError("runtime lock must pin every package with ==")
        name, version = line.split("==", 1)
        pins[name] = version
    if not pins:
        raise ValueError("runtime lock is empty")
    return pins


def _current(app_root: Path) -> Path | None:
    current = _deps_root(app_root) / "current"
    try:
        target = current.resolve(strict=True)
    except (OSError, RuntimeError):
        return None
    return target if target.is_dir() else None


def _imports_ok(target: Path, requirements: Path) -> bool:
    try:
        expected = _pins(requirements)
    except (OSError, ValueError):
        return False
    code = (
        "import importlib.metadata as metadata\n"
        "import pathlib,re,sys\n"
        f"root=pathlib.Path({str(target)!r}).resolve()\n"
        f"expected={expected!r}\n"
        f"imports={IMPORTS!r}\n"
        "sys.path.insert(0,str(root))\n"
        "for name in imports:\n"
        "    mod=__import__(name)\n"
        "    path=pathlib.Path(mod.__file__).resolve()\n"
        "    assert path == root or root in path.parents, name\n"
        "def normalise(name): return re.sub(r'[-_.]+','-',name).lower()\n"
        "found={normalise(dist.metadata['Name']):dist.version for dist in metadata.distributions(path=[str(root)])}\n"
        "assert all(found.get(normalise(name)) == version for name,version in expected.items())\n"
        "print('briefing-runtime-ok')"
    )
    completed = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return completed.returncode == 0 and "briefing-runtime-ok" in completed.stdout


def _runtime_dir_ready(target: Path, digest: str, requirements: Path) -> bool:
    try:
        metadata = json.loads((target / ".runtime.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return (
        metadata.get("requirements_sha256") == digest
        and all((target / module).is_dir() for module in MODULES)
        and _imports_ok(target, requirements)
    )


def _switch_current(deps_root: Path, current: Path, target: Path) -> None:
    temporary_link = deps_root / f".current-{os.getpid()}-{secrets.token_hex(4)}"
    temporary_link.symlink_to(target.name)
    temporary_link.replace(current)


def check(app_root: Path = APP_ROOT) -> dict:
    requirements = _requirements(app_root)
    if not requirements.is_file():
        return {
            "ok": False,
            "status": "missing-requirements",
            "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        }
    target = _current(app_root)
    if target is None:
        return {
            "ok": False,
            "status": "not-installed",
            "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        }
    marker = target / ".runtime.json"
    try:
        metadata = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        metadata = {}
    digest_ok = metadata.get("requirements_sha256") == _digest(requirements)
    imports_ok = _imports_ok(target, requirements)
    return {
        "ok": digest_ok and imports_ok,
        "status": "ready" if digest_ok and imports_ok else "stale-or-broken",
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "modules": list(MODULES),
        "requirements_match": digest_ok,
        "imports_ok": imports_ok,
    }


def install(app_root: Path = APP_ROOT) -> dict:
    if sys.version_info < (3, 11):
        return {"ok": False, "status": "python-too-old"}
    requirements = _requirements(app_root)
    if not requirements.is_file():
        return {"ok": False, "status": "missing-requirements"}
    deps_root = _deps_root(app_root)
    current = deps_root / "current"
    _private_dir(deps_root)
    digest = _digest(requirements)
    version_dir = deps_root / f"briefing-{digest[:12]}"
    if _runtime_dir_ready(version_dir, digest, requirements):
        _switch_current(deps_root, current, version_dir)
        result = check(app_root)
        result["installed"] = result["ok"]
        result["reused"] = result["ok"]
        return result
    staging = deps_root / f".install-{os.getpid()}-{secrets.token_hex(4)}"
    if staging.exists():
        shutil.rmtree(staging)
    _private_dir(staging)
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--no-input",
            "--upgrade",
            "--target",
            str(staging),
            "--requirement",
            str(requirements),
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=300,
    )
    if completed.returncode != 0:
        shutil.rmtree(staging, ignore_errors=True)
        return {
            "ok": False,
            "status": "pip-failed",
            "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        }
    _secure_tree(staging)
    (staging / ".runtime.json").write_text(
        json.dumps(
            {
                "schema": 1,
                "python": f"{sys.version_info.major}.{sys.version_info.minor}",
                "requirements_sha256": digest,
                "modules": list(MODULES),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    (staging / ".runtime.json").chmod(0o600)
    if not _runtime_dir_ready(staging, digest, requirements):
        shutil.rmtree(staging)
        return {
            "ok": False,
            "status": "imports-failed",
            "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        }
    target = version_dir
    if version_dir.exists():
        target = deps_root / f"briefing-{digest[:12]}-{secrets.token_hex(4)}"
    staging.replace(target)
    _switch_current(deps_root, current, target)
    result = check(app_root)
    result["installed"] = result["ok"]
    result["reused"] = False
    if result["ok"] and target != version_dir and version_dir.is_dir():
        shutil.rmtree(version_dir, ignore_errors=True)
    return result


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    if args not in (["check"], ["install"]):
        print("usage: bootstrap_runtime.py check|install", file=sys.stderr)
        return 2
    result = check() if args[0] == "check" else install()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
