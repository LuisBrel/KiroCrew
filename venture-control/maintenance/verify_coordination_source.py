#!/usr/bin/env python3
"""Validate Venture workflow source with the exact reviewed native Core validator.

Read-only source preflight: no model, task, artifact, app install, API call or
permission grant. The validator stays canonical in Core; it is not copied here.
A missing or different Core source fails rather than silently skipping the gate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import stat
import sys
import types

CORE_REVISION = "09f5f0d2f71378ff4c2f2c72b957f8303d2a36f0"
VALIDATOR_BLOB = "72202c203bf239bca07fcda63780927293703a74"
VALIDATOR_PATH = "src/kiro_crew/workflows/validate.py"
DEFAULT_WORKFLOW = Path(__file__).resolve().parents[1] / "workflows/coordination_plan.py"
MAX_SOURCE_BYTES = 262144


class SourceCheckError(ValueError):
    """A required, reviewed input is absent or cannot be verified."""


def git_blob(raw: bytes) -> str:
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_source(path: Path, limit: int = MAX_SOURCE_BYTES) -> bytes:
    path = Path(path).expanduser().absolute()
    if path.resolve(strict=True) != path or not stat.S_ISREG(path.lstat().st_mode):
        raise SourceCheckError("Source must be a regular file without symlink redirection")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise SourceCheckError("Source exceeds the bounded read limit")
    return raw


def load_native_validator(core_root: Path):
    raw = read_source(Path(core_root).expanduser().absolute() / VALIDATOR_PATH)
    if git_blob(raw) != VALIDATOR_BLOB:
        # A Windows checkout (core.autocrlf) stores CRLF while Git hashes the LF form.
        # Accept it only if the LF bytes are the reviewed blob, and run those bytes.
        raw = raw.replace(b"\r\n", b"\n")
        if git_blob(raw) != VALIDATOR_BLOB:
            raise SourceCheckError("Native validator differs from the reviewed blob; review Core changes first")
    # Execute the already verified bytes, never re-open a path after checking it.
    # Core's validator uses stdlib only. No app or host services are imported.
    name = "_venture_verified_core_" + VALIDATOR_BLOB
    module = types.ModuleType(name)
    module.__file__ = VALIDATOR_PATH
    previous = sys.modules.get(name)
    sys.modules[name] = module  # dataclass definitions resolve their owning module
    try:
        exec(compile(raw, VALIDATOR_PATH, "exec"), module.__dict__)
    finally:
        if previous is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = previous
    return module, raw


def verify(core_root: Path, workflow: Path = DEFAULT_WORKFLOW) -> dict:
    module, validator_raw = load_native_validator(core_root)
    source_raw = read_source(workflow)
    source = source_raw.decode("utf-8")
    result = module.validate(source)
    surface_errors = module.check_ctx_surface(source, module.CORE_CTX_SURFACE) if result.ok else []
    passed = result.ok and not surface_errors
    return {
        "schema": "venture.native-workflow-source-check.v1",
        "status": "source-compatible" if passed else "blocked",
        "validator": {
            "repository": "nibelung-vault/KiroCrew",
            "reviewed_revision": CORE_REVISION,
            "path": VALIDATOR_PATH,
            "git_blob": git_blob(validator_raw),
            "sha256": hashlib.sha256(validator_raw).hexdigest(),
        },
        "workflow": {
            "git_blob": git_blob(source_raw),
            "sha256": hashlib.sha256(source_raw).hexdigest(),
        },
        "static_errors": list(result.errors),
        "surface_errors": surface_errors,
        "surface_check_ran": bool(result.ok),
        "installed_core_revision_verified": False,
        "runtime_verified": False,
        "permissions_granted": False,
        "implementation_authorized": False,
        "artifact_saved": False,
        "note": "Source compatibility only; actual host admission, tools, budgets and runtime results remain unverified.",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-root", type=Path, required=True)
    parser.add_argument("--workflow", type=Path, default=DEFAULT_WORKFLOW)
    args = parser.parse_args(argv)
    try:
        report = verify(args.core_root, args.workflow)
    except (SourceCheckError, OSError, UnicodeError, ValueError, RecursionError) as exc:
        report = {
            "schema": "venture.native-workflow-source-check.v1", "status": "blocked",
            "reason": type(exc).__name__,
            "message": str(exc) if isinstance(exc, SourceCheckError) else "Source input is missing, unreadable or malformed",
            "runtime_verified": False, "implementation_authorized": False,
        }
        code = 2
    else:
        code = 0 if report["status"] == "source-compatible" else 1
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
