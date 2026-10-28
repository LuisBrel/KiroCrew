"""The deterministic multi-site travel scan runner."""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPT = APP / "skills" / "trip-planner" / "scripts" / "travel_scan.py"


def module():
    spec = importlib.util.spec_from_file_location("travel_scan_test", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(loaded)
    return loaded


def args(**overrides):
    values = dict(
        suite="all",
        from_airport="BCN",
        to_airport="LIS",
        depart="2027-03-21",
        return_date="2027-03-28",
        destination="Lisbon",
        country="Portugal",
        checkin="2027-03-21",
        checkout="2027-03-28",
        adults=2,
        rooms=1,
        currency="EUR",
        space="test-travel-scan",
        timeout=180,
        dry_run=True,
    )
    values.update(overrides)
    return argparse.Namespace(**values)


def test_dry_run_builds_the_fixed_five_site_set() -> None:
    rows = module().scan(args())
    assert rows["ok"] is True
    assert rows["dry_run"] is True
    assert rows["session_filing"]["attempted"] is False
    assert [row["site"] for row in rows["sites"]] == [
        "google-flights",
        "skyscanner",
        "opodo",
        "booking",
        "airbnb",
    ]
    assert all(row["site_pack"].endswith(".md") for row in rows["sites"])


def test_browser_script_uses_one_read_only_task_and_fixes_google_adults() -> None:
    scan = module()
    script = scan.browser_script(
        "test-space",
        [("google-flights", "https://www.google.com/travel/flights")],
        adults=2,
    )
    assert 'taskSpace("test-space")' in script
    assert 'aria-label' in script
    assert '"Add adult"' in script
    assert '"Done"' in script
    assert "task.finish({ keep: [] })" in script
    for forbidden in (
        "Select a flight",
        "Selecciona tu vuelo",
        "price freeze",
        "Congela este precio",
        "book",
        "payment",
    ):
        assert forbidden not in script


def test_result_marker_is_read_from_stdout_or_stderr() -> None:
    scan = module()
    payload = [{"site": "opodo", "rowCount": 6, "blocked": False}]
    text = "TRAVEL_SCAN_RESULTS=" + json.dumps(payload)
    assert scan.parse_results(text) == payload
    assert scan.parse_results("noise\n" + text + "\n") == payload


def test_cli_dry_run_is_machine_readable() -> None:
    result = subprocess.run(
        [
            "python3",
            str(SCRIPT),
            "flights",
            "--depart",
            "2027-03-21",
            "--return-date",
            "2027-03-28",
            "--checkin",
            "2027-03-21",
            "--checkout",
            "2027-03-28",
            "--adults",
            "2",
            "--dry-run",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["ok"] is True
    assert len(data["sites"]) == 3


def test_dashboard_session_is_filed_by_the_scanner(monkeypatch) -> None:
    scan = module()
    calls = []

    def fake_call(name, payload):
        calls.append((name, payload))
        return "Filed this session in `Personal/travel-agent/2027-03-BCN-LIS`."

    monkeypatch.setattr(scan, "_call_dashboard_tool", fake_call)
    monkeypatch.setenv("KIROCREW_SESSION_KEY", "dashboard:travel-test")
    monkeypatch.delenv("KIROCREW_STUB_SESSION_TOKEN", raising=False)

    row = scan.file_session(args())

    assert row["attempted"] is True
    assert row["ok"] is True
    assert row["folder"] == "Personal/travel-agent/2027-03-BCN-LIS"
    assert calls == [
        (
            "chat_folder_file_self",
            {"folder": "Personal/travel-agent/2027-03-BCN-LIS"},
        )
    ]


def test_background_session_does_not_try_to_touch_the_sidebar(monkeypatch) -> None:
    scan = module()
    monkeypatch.setenv("KIROCREW_SESSION_KEY", "subagent:travel")
    monkeypatch.delenv("KIROCREW_STUB_SESSION_TOKEN", raising=False)

    row = scan.file_session(args())

    assert row == {
        "attempted": False,
        "reason": "background or non-dashboard session",
    }


def test_kirocrew_python_resolves_beside_the_installed_cli(
    monkeypatch, tmp_path
) -> None:
    scan = module()
    monkeypatch.delenv("KIROCREW_RUNTIME_PYTHON", raising=False)
    cli = tmp_path / "bin" / "kirocrew"
    python = cli.parent / "python3.12"
    python.parent.mkdir()
    cli.touch()
    python.touch()
    monkeypatch.setattr(
        scan,
        "_kirocrew_command",
        lambda: str(cli),
    )

    assert scan._kirocrew_python() == str(python)


def test_dashboard_filing_failure_is_fail_closed(monkeypatch) -> None:
    scan = module()
    monkeypatch.setattr(
        scan,
        "_call_dashboard_tool",
        lambda name, payload: "Error: folder refused",
    )
    monkeypatch.setenv("KIROCREW_SESSION_KEY", "dashboard:travel-test")
    monkeypatch.delenv("KIROCREW_STUB_SESSION_TOKEN", raising=False)

    row = scan.scan(args())

    assert row["ok"] is False
    assert row["stage"] == "session_filing"
    assert row["session_filing"]["ok"] is False
