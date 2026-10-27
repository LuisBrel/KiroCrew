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
