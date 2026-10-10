from __future__ import annotations

import asyncio
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

# R30 M2 plumbing: the engine imports served only the engine tests, which stay in the repository
# (pipeline.history_execution imports fcntl, so they cannot even be imported on Windows).

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "configs/history-workflows/katherine-johnson-48s-v1.json"


def _manifest() -> dict:
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def _node(plan: dict, node_id: str) -> dict:
    return next(node for node in plan["nodes"] if node["id"] == node_id)


def _load_studio_server():
    path = ROOT / "backend/studio/server.py"
    spec = importlib.util.spec_from_file_location("history_export_server_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_history_ui_uses_verified_chunk_export_not_an_unbound_download() -> None:
    helper = (ROOT / "ui/dist/production/history_export.mjs").read_text()
    page = (ROOT / "ui/dist/production/history.mjs").read_text()
    assert '"/export-chunk?"' in helper
    assert "Complete video hash differs from its receipt" in helper
    assert "chunk_sha256" in helper and "target.sha256" in helper and "target.bytes" in helper
    assert "readVerifiedVideo" in page
    assert "output.sha256" in page and "output.bytes" in page and "run.id" in page
    assert "window.open(" not in page
