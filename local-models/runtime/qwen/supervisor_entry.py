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
    "qwen4-35b-a3b-oq8e-mtp": {"context": 1048576, "name": "Qwen4 35B A3B oQ8e MTP"},
    "qwen4-35b-a3b-oq4e-mtp": {"context": 1048576, "name": "Qwen4 35B A3B oQ4e MTP"},
    "inkling-2-mini-oq4e-mtp": {"context": 1048576, "name": "Inkling 2 Mini 26B A5.4B oQ4e MTP"},
    "Nanbeige4.3-3B-oQ8e": {"context": 65536, "name": "Nanbeige4.3-3B oQ8e (64K)"},
    "LFM2.5-24B-A2B-MLX-4bit": {"context": 131072, "name": "LFM2.5 24B A2B MLX 4-bit (128K)"},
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


# Routes whose model files were removed from disk (cleanup 2026-12-09). They stay
# out of the advertised catalogue and the alias table so clients never see a model
# that answers "Model not found". ``OMLX_OWNER`` (flint-oq6e) is NOT removed from
# MODEL_TABLE or the exclusive-route set: it is the shared oMLX server's owner key
# and the supervisor refuses to start without it.
_RETIRED = frozenset({
    "flint-oq6e",
    "nemotron-3.5-lightning-30b-a3b",
    "nemotron-3.5-lightning-30b-a3b-mtp",
    "solstice-27b-oQ4e",
    "solstice-27b-oQ6e",
    "qwen3.8-27b-solstice-oq4e",
    "qwen3.8-27b-solstice-oq6e",
    "qwen3.6-35b-a3b-oq4e-mtp",
    "occamy-1.0-oq6e-mtp",
    "tiel-coder-35b-a3b-oq6e-mtp",
    "lfm2.5-2.6b",
    "thinklite-27b-mlx-mtp",
    "qwen3.8-flash-next-v31-mtp",
    "qwen3.8-flash-next-v31-ngram",
})
def prune_retired_routes(supervisor) -> None:
    if _RETIRED & set(_REQUIRED):
        raise RuntimeError("a required route is listed as retired")
    owner = supervisor.OMLX_OWNER
    for name in _RETIRED:
        supervisor.ADVERTISED_MODELS.pop(name, None)
        if name != owner:
            supervisor.ALIASES.pop(name, None)
            supervisor.WIRE_IDS.pop(name, None)
    kept = {n for n in supervisor.EXCLUSIVE_ROUTES_BY_OWNER[owner] if n not in _RETIRED or n == owner}
    supervisor.EXCLUSIVE_ROUTES_BY_OWNER[owner] = frozenset(kept)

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
    prune_retired_routes(supervisor)
    return supervisor.main()


if __name__ == "__main__":
    raise SystemExit(main())
