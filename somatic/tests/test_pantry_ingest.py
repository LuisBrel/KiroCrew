"""Exercise the pantry CLI across separate processes and database connections."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

from conftest import ROOT

CLI = ROOT / "scripts" / "pantry_ingest.py"
SALMON = "salmon_wild_cooked"


def run_cli(db_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(CLI), "--db", str(db_path), *args],
        check=False, capture_output=True, text=True,
    )


def stock(db_path: Path) -> float:
    with closing(sqlite3.connect(db_path)) as conn:
        return float(conn.execute("SELECT stock_grams FROM pantry_inventory WHERE food_id = ?", (SALMON,)).fetchone()[0])


def test_json_set_and_file_add_are_persisted(tmp_path: Path) -> None:
    db_path = tmp_path / "cli.db"
    result = run_cli(db_path, "--json", json.dumps([{"food_id": SALMON, "grams": 500}]), "--mode", "set")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["restock"]["updated"] == 1
    assert stock(db_path) == 500

    items = tmp_path / "restock.json"
    items.write_text(json.dumps([{"food_id": SALMON, "grams": 125}]), encoding="utf-8")
    result = run_cli(db_path, "--file", str(items))
    assert result.returncode == 0, result.stderr
    assert stock(db_path) == 625
    status = run_cli(db_path, "--status")
    assert status.returncode == 0, status.stderr
    assert next(row for row in json.loads(status.stdout)["pantry_in_plan"] if row["food_id"] == SALMON)["stock_grams"] == 625


def test_banned_item_rolls_back_whole_batch(tmp_path: Path) -> None:
    db_path = tmp_path / "cli.db"
    assert run_cli(db_path, "--json", json.dumps([{"food_id": SALMON, "grams": 500}])).returncode == 0
    result = run_cli(db_path, "--json", json.dumps([{"food_id": SALMON, "grams": 125}, {"name": "Ground Flaxseed", "grams": 80}]))
    assert result.returncode != 0
    assert "flax" in result.stderr.lower()
    assert stock(db_path) == 500
