"""Tests for multi-venture Command, Growth, and Compute views."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from views.business import Reader, Rejected  # noqa: E402
from views.routes import register_routes  # noqa: E402
from views.ventures import (  # noqa: E402
    venture_command_view,
    venture_compute_view,
    venture_growth_view,
    ventures_list_view,
)


def _make_venture(tmp_path: Path, slug: str = "ios-apps") -> Reader:
    vdir = tmp_path / "Ventures" / slug
    vdir.mkdir(parents=True)
    (vdir / "venture.json").write_text(json.dumps({
        "schema": "venture.control.v1",
        "slug": slug,
        "name": "iOS & Apple Apps",
        "kind": "product",
        "status": "incubating",
    }))
    (vdir / "status.md").write_text("# Status\nlast_updated: 2026-12-02\nsummary: Ready for App #1 spec.\n")
    (vdir / "apps.json").write_text(json.dumps([
        {"slug": "app-01", "name": "App 01", "platform": "ios-swift6", "stage": "ideation", "privacy_manifest": "pending"}
    ]))
    (vdir / "milestones.json").write_text(json.dumps([{"id": "m1", "title": "Spec", "status": "todo"}]))
    (vdir / "blockers.json").write_text(json.dumps([{"id": "b1", "title": "Need concept", "severity": "medium"}]))
    (vdir / "decisions.json").write_text(json.dumps([{"id": "d1", "question": "Pick App 1?", "status": "waiting"}]))
    (vdir / "growth.json").write_text(json.dumps([{"channel": "LinkedIn", "status": "active", "metric": "0"}]))
    (vdir / "compute-budget.json").write_text(json.dumps({
        "period": "monthly",
        "local": {"provider": "oMLX", "allocated_hours": 30},
        "cloud": [{"provider": "Antigravity", "allocated": 30, "unit": "percent_pool"}],
    }))
    return Reader(tmp_path)


def test_ventures_list_and_command_views(tmp_path: Path):
    reader = _make_venture(tmp_path, "ios-apps")
    listed = ventures_list_view(reader)
    assert len(listed["ventures"]) == 1
    v = listed["ventures"][0]
    assert v["slug"] == "ios-apps"
    assert v["apps_count"] == 1
    assert v["open_blockers"] == 1
    assert v["pending_decisions"] == 1

    cmd = venture_command_view(reader, "ios-apps")
    assert cmd["latest_status"]["summary"] == "Ready for App #1 spec."
    assert cmd["apps"][0]["privacy_manifest"] == "pending"
    assert len(cmd["milestones"]) == 1


def test_growth_and_compute_telemetry_unknown(tmp_path: Path):
    reader = _make_venture(tmp_path, "ios-apps")
    growth = venture_growth_view(reader, "ios-apps")
    assert growth["telemetry_status"] == "unknown"
    assert growth["channels"][0]["channel"] == "LinkedIn"

    comp = venture_compute_view(reader, "ios-apps")
    assert comp["telemetry_status"] == "unknown"
    assert comp["local"]["allocated_hours"] == 30
    assert comp["cloud"][0]["provider"] == "Antigravity"


def test_invalid_or_missing_venture_rejected(tmp_path: Path):
    reader = _make_venture(tmp_path, "ios-apps")
    with pytest.raises(Rejected):
        venture_command_view(reader, "../etc")
    with pytest.raises(Rejected):
        venture_command_view(reader, "nonexistent")


def test_routes_registered(monkeypatch):
    import types
    monkeypatch.setitem(sys.modules, "kiro_crew", types.ModuleType("kiro_crew"))
    monkeypatch.setitem(sys.modules, "kiro_crew.apps", types.ModuleType("kiro_crew.apps"))
    rr = types.ModuleType("kiro_crew.apps.route_registry")
    rr.AppRoute = lambda method, path, fn: types.SimpleNamespace(method=method, path=path, fn=fn)
    monkeypatch.setitem(sys.modules, "kiro_crew.apps.route_registry", rr)
    paths = {r.path for r in register_routes()}
    assert "/views/ventures" in paths
    assert "/views/ventures/command" in paths
    assert "/views/ventures/growth" in paths
    assert "/views/ventures/compute" in paths
