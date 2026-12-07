#!/usr/bin/env python3
"""Start the installed supervisor with the configured shared-model routes.

The runtime copy can be refreshed independently of the app bundle. Preserve
its existing routes, and restore these two app-supported routes before it
starts; never bypass the supervisor's capacity or request admission logic.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

_REQUIRED = {
    "inkling-2-mini-oq4e-mtp": {"context": 1048576, "name": "Inkling 2 Mini 26B A5.4B oQ4e MTP"},
    "tiel-coder-35b-a3b-oq6e-mtp": {"context": 262144, "name": "Tiel-Coder 35B A3B oQ6e MTP"},
}


def register_required_routes(supervisor) -> None:
    owner = supervisor.OMLX_OWNER
    if owner not in supervisor.MODEL_TABLE or owner not in supervisor.EXCLUSIVE_ROUTES_BY_OWNER:
        raise RuntimeError("shared oMLX owner is unavailable; refusing route registration")
    for name, metadata in _REQUIRED.items():
        existing = supervisor.ALIASES.get(name, owner)
        if existing != owner or name in supervisor.WIRE_IDS:
            raise RuntimeError("shared model route conflicts with supervisor configuration")
        supervisor.ALIASES[name] = owner
        supervisor.ADVERTISED_MODELS.setdefault(name, dict(metadata))
    existing_routes = supervisor.EXCLUSIVE_ROUTES_BY_OWNER[owner]
    supervisor.EXCLUSIVE_ROUTES_BY_OWNER[owner] = frozenset(existing_routes) | frozenset(_REQUIRED)


def main() -> int:
    home = Path(os.environ.get("KIROCREW_HOME") or (Path.home() / ".kiro/crew"))
    runtime = Path(os.environ.get("QWEN_WORKSPACE") or (home / "apps/local-models/data/runtime"))
    path = runtime / "qwen_supervisor.py"
    spec = importlib.util.spec_from_file_location("local_models_runtime_supervisor", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("local supervisor runtime is unavailable")
    supervisor = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = supervisor
    spec.loader.exec_module(supervisor)
    register_required_routes(supervisor)
    return supervisor.main()


if __name__ == "__main__":
    raise SystemExit(main())
