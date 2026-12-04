#!/usr/bin/env python3
"""Resolve and health-check Personal Crew's shared local Laya runtime.

The interpreter path is machine state, not app source. Store it in the private
``data/laya-runtime.json`` file or set ``PERSONAL_CREW_LAYA_PYTHON``. This lets
KiroCrew, Antigravity and Codex invoke the same tested runtime without copying a
venv into the app or silently downloading a checkpoint.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_ROOT = HERE.parents[2]
INSTALLED_ROOT = Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"
ENV_PYTHON = "PERSONAL_CREW_LAYA_PYTHON"
ENV_APP_ROOT = "PERSONAL_CREW_APP_ROOT"


def app_root() -> Path:
    explicit = os.environ.get(ENV_APP_ROOT)
    if explicit:
        return Path(explicit).expanduser().resolve()
    # Prefer the installed app when running source-side tools: its private data
    # directory contains the already bootstrapped, pinned checkpoint.
    if (INSTALLED_ROOT / "data" / "models").is_dir():
        return INSTALLED_ROOT
    return SOURCE_ROOT


def _configured_python(root: Path) -> str:
    env_path = os.environ.get(ENV_PYTHON, "").strip()
    if env_path:
        return str(Path(env_path).expanduser())
    try:
        config = json.loads((root / "data" / "laya-runtime.json").read_text(encoding="utf-8"))
        value = config.get("python") if isinstance(config, dict) else None
        return str(Path(value).expanduser()) if isinstance(value, str) and value.strip() else ""
    except (OSError, ValueError):
        return ""


def candidates(root: Path | None = None) -> list[str]:
    root = root or app_root()
    configured = _configured_python(root)
    values = [configured, os.environ.get("KIROCREW_RUNTIME_PYTHON", ""), sys.executable,
              shutil.which("python3") or ""]
    out = []
    for value in values:
        if not value:
            continue
        expanded = str(Path(value).expanduser())
        if expanded not in out and Path(expanded).is_file() and os.access(expanded, os.X_OK):
            out.append(expanded)
    return out


def probe(python: str, root: Path, smoke: bool = False) -> dict:
    code = r'''
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
sys.path.insert(0, str(root / "skills" / "personal-crew" / "scripts"))
try:
 import laya_mlx
 from laya_categories import load_local_classifier
 model = load_local_classifier(root)
 result = {"import": True, "checkpoint": True, "version": getattr(laya_mlx, "__version__", "unknown")}
 if sys.argv[2] == "smoke":
  answer = model.predict("A synthetic local runtime health check for a research paper.", {
   "category": {"type": "choice", "instructions": "Choose the closest topic.",
                "criteria": ["AI research paper or scientific findings", "Company or industry news"]}
  })
  choice = answer["answers"]["category"]["choice"]
  if choice not in ("AI research paper or scientific findings", "Company or industry news"):
   raise ValueError("unexpected smoke output")
  result["inference"] = True
 print(json.dumps(result))
except Exception as e:
 print(json.dumps({"import": False, "checkpoint": False, "inference": False,
                   "error": type(e).__name__}))
 sys.exit(1)
'''
    try:
        run = subprocess.run([python, "-c", code, str(root), "smoke" if smoke else "load"],
                             capture_output=True, text=True, timeout=180, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "error": type(exc).__name__}
    try:
        result = json.loads(run.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        result = {"ok": False, "error": "invalid_health_output"}
    result["ok"] = run.returncode == 0 and bool(result.get("checkpoint")) and (not smoke or bool(result.get("inference")))
    return result


def resolve(root: Path | None = None) -> tuple[str | None, dict]:
    root = root or app_root()
    errors = []
    for python in candidates(root):
        report = probe(python, root, smoke=False)
        if report.get("ok"):
            return python, {"ok": True, "python": python, "app_root": str(root), **report}
        errors.append({"python": python, **report})
    return None, {"ok": False, "app_root": str(root), "candidates": errors,
                  "error": "no interpreter has laya_mlx and the verified local checkpoint"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=("resolve", "health"))
    ap.add_argument("--smoke", action="store_true", help="run one synthetic local inference")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    python, report = resolve()
    if python and args.smoke:
        report = {"ok": False, "python": python, "app_root": str(app_root()),
                  **probe(python, app_root(), smoke=True)}
    if args.command == "resolve" and python and not args.json:
        print(python)
    else:
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report.get("ok") else 78


if __name__ == "__main__":
    raise SystemExit(main())
