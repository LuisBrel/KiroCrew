"""Tests for Personal Crew FinancePanel and /finance routes."""
from __future__ import annotations

import json
import sys
from types import SimpleNamespace
from pathlib import Path

import pytest

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from backend.core import PanelError  # noqa: E402
from backend.finance import FinancePanel  # noqa: E402
from backend.panel import Panel  # noqa: E402
from backend.routes import build_routes  # noqa: E402


def test_finance_panel_overview_and_artifact_guards(tmp_path: Path) -> None:
    (tmp_path / "app.json").write_text('{"version":"0.19.9"}', encoding="utf-8")
    artifacts = tmp_path / "data" / "finance" / "artifacts"
    artifacts.mkdir(parents=True)
    html_file = artifacts / "personal-finance-overview.html"
    html_file.write_text("<html><body><h1>Private</h1></body></html>", encoding="utf-8")

    raw_dir = tmp_path / "data" / "finance" / "raw" / "pepe" / "20261121T220000Z"
    raw_dir.mkdir(parents=True)
    (raw_dir / "manifest.json").write_text(
        json.dumps({
            "scanned_at": "20261121T220000Z",
            "laya_route": {"site_pack": "pepe-energy"},
            "receipt": {"ok": True, "months_visible": 15, "api_baseline_routes": ["/a", "/b"]},
            "pdfs": [{"file": "001.pdf", "bytes": 100, "sha256": "abc"}],
        }),
        encoding="utf-8",
    )

    fp = FinancePanel(tmp_path)
    ov = fp.overview()
    assert ov["ok"] is True
    assert ov["local_only"] is True
    assert ov["has_dashboard"] is True
    assert len(ov["artifacts"]) == 1
    assert ov["scans"][0]["pdf_count"] == 1

    art = fp.read_artifact("personal-finance-overview.html")
    assert art["id"] == "personal-finance-overview.html"
    assert "Private" in art["content"]

    with pytest.raises(PanelError):
        fp.read_artifact("../secret.txt")
    with pytest.raises(PanelError):
        fp.read_artifact("missing.html")

    # A symlink into a sibling whose name shares the artifacts prefix must not
    # pass a string-prefix containment test.
    sibling = artifacts.parent / "artifacts-private"
    sibling.mkdir()
    (sibling / "secret.html").write_text("private sibling", encoding="utf-8")
    (artifacts / "linked").symlink_to(sibling, target_is_directory=True)
    with pytest.raises(PanelError):
        fp.read_artifact("linked/secret.html")


def test_finance_refresh_invokes_only_fixed_local_commands(tmp_path: Path, monkeypatch) -> None:
    script = tmp_path / 'skills/household-finance/scripts/finance.py'
    script.parent.mkdir(parents=True)
    script.touch()
    calls = []
    def run(args, **kwargs):
        calls.append(args)
        return SimpleNamespace(returncode=0, stdout='{"ok": true}', stderr='')
    monkeypatch.setattr('backend.finance.subprocess.run', run)
    panel = FinancePanel(tmp_path)
    result = panel.refresh_artifact()
    assert result['ok'] is True
    assert [call[-1] for call in calls] == ['analyze', 'artifact', 'publish-artifact']
    assert all(call[1] == str(script) and call[2:4] == ['--data-dir', str(panel.data_dir)] for call in calls)


def test_finance_refresh_stops_after_local_command_failure(tmp_path: Path, monkeypatch) -> None:
    script = tmp_path / 'skills/household-finance/scripts/finance.py'
    script.parent.mkdir(parents=True)
    script.touch()
    calls = []
    def run(args, **kwargs):
        calls.append(args)
        return SimpleNamespace(returncode=1, stdout='', stderr='fixture failure')
    monkeypatch.setattr('backend.finance.subprocess.run', run)
    with pytest.raises(PanelError):
        FinancePanel(tmp_path).refresh_artifact()
    assert len(calls) == 1
    assert calls[0][-1] == 'analyze'


def test_finance_routes_registered(tmp_path: Path) -> None:
    (tmp_path / "app.json").write_text('{"version":"0.19.9"}', encoding="utf-8")
    routes = {(m, p) for m, p, _ in build_routes(Panel(tmp_path))}
    assert ("GET", "/finance") in routes
    assert ("GET", "/finance/artifact") in routes
    assert ("POST", "/finance/refresh") in routes
