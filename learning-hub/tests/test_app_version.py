"""The app version lives in app.json; every other place that carries it must say the same (R16 H6).

Carriers: the study ledger's ``APP_VERSION`` (written into every ledger entry), the conductor MCP server's
``serverInfo.version`` and each course MCP server's ``serverInfo.version`` (both read through a real stdio
``initialize``), and the head entry of the app's CHANGELOG.md. Offline: no network, no app data written.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
# This release (round 2 G8). A version bump changes RELEASE, app.json, every carrier below and the CHANGELOG head.
RELEASE = "0.9.1"
# The work the 0.3.2 entry must report, one bullet each: the R24 engine work and the round-2 fixes.
R2_ITEMS = ("B2S", "G1", "G2", "G4", "G5", "G6", "G7", "G8", "G9", "G11", "R24")
# The R22 work items the 0.3.1 entry (kept below) reports, one bullet each.
R22_ITEMS = ("F1", "F3", "F4", "F5a", "F6")
# The R17 work items the 0.3.0 entry (kept below) reports, one bullet each.
R17_ITEMS = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "K9", "K10", "K11", "K12", "K13")


def manifest_version() -> str:
    version = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))["version"]
    assert SEMVER.match(version), version
    return version


def initialize(*args: str) -> dict:
    run = subprocess.run([sys.executable, *args], cwd=str(ROOT),
                         input=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize"}) + "\n",
                         capture_output=True, text=True, timeout=60,
                         env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    return json.loads(run.stdout.splitlines()[0])["result"]["serverInfo"]


def test_study_ledger_records_the_manifest_version(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "backend"))
    spec = importlib.util.spec_from_file_location("study_timer_version_under_test", ROOT / "backend/study_timer.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.APP_VERSION == manifest_version()


def test_conductor_mcp_server_reports_the_manifest_version():
    info = initialize("mcp/conductor.py")
    assert info["name"] == "learning-hub-conductor"
    assert info["version"] == manifest_version()


@pytest.mark.parametrize("course", ["math-analysis", "german"])
def test_course_mcp_server_reports_the_manifest_version(course):
    info = initialize("mcp/course.py", "--course", course)
    assert info["name"] == "learning-hub-" + course
    assert info["version"] == manifest_version()


def test_changelog_heads_with_the_manifest_version():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert text.startswith("# Change log\n")
    heads = re.findall(r"^## (\S+)", text, re.M)
    assert heads and heads[0] == manifest_version(), heads[:2]


def test_the_manifest_is_this_release():
    assert manifest_version() == RELEASE


def _entry_tags(entry: str, pattern: str) -> list:
    bullets = [line for line in entry.splitlines() if line.startswith("- ")]
    tags = [re.findall(pattern, line) for line in bullets]
    assert all(len(t) == 1 for t in tags), [b[:60] for b, t in zip(bullets, tags) if len(t) != 1]
    return sorted(t[0] for t in tags)


def test_the_release_entry_documents_what_shipped():
    """This release's own gate. It names its own work rather than borrowing the previous
    entry's words: the composer's Create button, the remembered choices it now sends, the
    retry that keeps them, and the plain request that is unchanged when nothing is chosen."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entries = re.split(r"^## ", text, flags=re.M)
    assert len(entries) > 5 and entries[1].startswith(RELEASE + " "), entries[1][:40]
    entry = entries[1].lower()
    for needle in ("create", "remembered", "retry", "unchanged"):
        assert needle in entry, f"the {RELEASE} entry does not mention {needle!r}"


def test_the_0_9_0_entry_still_documents_its_own_work():
    """The previous release's gate, kept pinned to the entry it belongs to: combining styles,
    remembering them, per-scene direction and one model load per voice were 0.9.0's work."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entries = re.split(r"^## ", text, flags=re.M)
    assert entries[2].startswith("0.9.0 "), entries[2][:40]
    entry = entries[2].lower()
    for needle in ("styles", "remembered", "per scene", "one model load", "chip"):
        assert needle in entry, f"the 0.9.0 entry does not mention {needle!r}"


def test_each_older_entry_still_reports_its_own_round():
    """The historical gates, each pinned to the entry it belongs to (0.3.2 and below)."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entries = re.split(r"^## ", text, flags=re.M)
    assert entries[3].startswith("0.8.1 "), "the 0.8.1 entry follows the 0.9.x entries"
    assert entries[4].startswith("0.8.0 "), "then the 0.8.0 entry"
    assert entries[5].startswith("0.7.0 "), "then the 0.7.0 entry"
    assert entries[6].startswith("0.6.0 "), "then the 0.6.0 entry"
    assert entries[7].startswith("0.5.0 "), "then the 0.5.0 entry"
    assert entries[8].startswith("0.4.0 "), "then the 0.4.0 entry"
    assert entries[9].startswith("0.3.2 "), "then the 0.3.2 entry"
    assert _entry_tags(entries[9], r"\((R24|R2 (?:G\d+|B2S))\)") == sorted(
        "R24" if item == "R24" else "R2 " + item for item in R2_ITEMS)
    assert entries[10].startswith("0.3.1 "), "then the 0.3.1 entry"
    assert _entry_tags(entries[10], r"\(R22 (F\d+a?)\)") == sorted(R22_ITEMS)
    assert entries[11].startswith("0.3.0 "), "then the 0.3.0 entry"
    assert _entry_tags(entries[11], r"\(R17 (K\d+)\)") == sorted(R17_ITEMS)
    assert "0.2.0" in [e.split()[0] for e in entries[12:]], "the 0.2.0 entry is kept below"
