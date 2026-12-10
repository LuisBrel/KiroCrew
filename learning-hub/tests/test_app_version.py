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
# This release. Runtime consumers read it from app.json.
RELEASE = "0.28.6"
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


def _entry(entries, version):
    """The CHANGELOG entry for *version*, found by name.

    By name, not by index: every release used to shift the entries below it, so these gates were
    edited on each bump and could silently end up pinning the wrong release.
    """
    for entry in entries[1:]:
        if entry.startswith(version + " "):
            return entry
    raise AssertionError(f"no CHANGELOG entry for {version}")


def test_the_release_entry_documents_what_shipped():
    """This release's own gate. It names its own work rather than borrowing a previous entry."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entries = re.split(r"^## ", text, flags=re.M)
    assert len(entries) > 5 and entries[1].startswith(RELEASE + " "), entries[1][:40]
    entry = _entry(entries, RELEASE).lower()
    for needle in ("0.28.6", "learning-hub--", "session_folders_check", "mcp/conductor.py", "namespaced"):
        assert needle.lower() in entry, f"the {RELEASE} entry does not mention {needle!r}"


def test_each_older_release_still_documents_its_own_work():
    """The previous releases' own gates, each pinned by name to the entry it belongs to."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entries = re.split(r"^## ", text, flags=re.M)
    gates = {
        "0.28.5": ("0.28.5", "roadmap_ids", "37 folders", "tutor_first_lesson.py", "study_package.json", "roadmap-diagram.mjs"),
        "0.28.4": ("0.28.4", "probe_evidence", "source: \"syntea\"", "unit_slides.py", "syntea_course.py", "syntea-ingestion"),
        "0.28.3": ("0.28.3", "roadmap-diagram.mjs", "lh-paths-req-list", "lh-paths-stages-grid", "objectboundingbox"),
        "0.28.2": ("0.28.2", "roadmap-diagram.mjs", "learning-paths.mjs", "lh-paths-lesson-row", "cleancoveragetext"),
        "0.28.1": ("0.28.1", "career-paths.mjs", "display-titles.json", "(linux)", "shell.mjs"),
        "0.28.0": ("0.28.0", "learning-paths.mjs", "python_checks", "33", "299"),
        "0.27.16": ("0.27.16", "mathml.py", "lh-check", "lh-sim", "missing-element"),
        "0.27.12": ("0.27.12", "top-left cross-correlation", "mathematical convolution", "zero-padding choices"),
        "0.27.11": ("0.27.11", "brief explanations", "answer checks", "one hint", "german approval verbs"),
        "0.27.10": ("0.27.10", "voting roles", "modal particles", "indirect object", "uniform-cost search",
                    "unaided exercise", "off-syllabus", "telescoping partial sums"),
        "0.27.9": ("0.27.9", "calendar streaks", "interval and point probabilities", "uniform-cost search",
                   "atomic claims", "approval request", "voting roles"),
        "0.27.8": ("0.27.8", "endpoint separation", "signed percentage", "binomial point masses",
                   "standalone problem", "calendar streaks", "causal direction"),
        "0.27.7": ("0.27.7", "follow-ups", "untouched values", "integer trial count", "geometric ratio", "prediction timing"),
        "0.27.6": ("0.27.6", "choosing formulas and methods", "applicable conditions", "statistics", "independent attempts"),
        "0.27.5": ("0.27.5", "math explanations", "sequence formulas", "quick-reply", "antigravity", "thinking effort"),
        "0.27.4": ("0.27.4", "foundations", "concrete example", "prerequisite", "mistake", "unsolved", "fraction bars"),
        "0.27.2": ("0.27.2", "fractional tolerances", "extrema", "quiz payloads", "python", "join", "inkling"),
        "0.27.1": ("0.27.1", "quiz markup", "exercise", "python", "german", "outer join"),
        "0.27.0": ("0.27.0", "source slides", "auto mode", "model picker", "pasted image", "interactive charts", "german"),
        "0.26.28": ("0.26.28", "lh-action", "lh-sim", "scratchpad", "sql-databases.json", "frontier learning harness"),
        "0.26.27": ("0.26.27", "_prewrap_auto_math", "richinlineinto", "course_roadmap", "interdisciplinary-knowledge"),
        "0.26.26": ("0.26.26", "metrics_store.py", "coaching_engine.py", "apple_outreach.py", "lh-mode"),
        "0.26.25": ("0.26.25", "scope-frame-stepper.mjs", "tutor_modes.py", "priority_tiers", "degree_progress.py"),
        "0.26.24": ("0.26.24", "render_sims.py", "scope-frame-stepper", "trailing"),
        "0.26.23": ("0.26.23", "scope-frame-stepper", "degree_progress.py", "chat.mjs", "course_intake.py"),
        "0.26.22": ("0.26.22", "'null'", "tutor_modes.py", "sql-join-explorer.mjs", "methods.py"),
        "0.26.21": ("0.26.21", "lh-check", "lh-sim", "alias", "skill.md"),
        "0.26.20": ("0.26.20", "guided", "lh-check", "lh-sim", "pz", "sql-databases"),
        "0.26.19": ("0.26.19", "worksheet setup", "sympy", "run limit"),
        "0.26.18": ("0.26.18", "highlighting", "timer", "exam-sheet"),
        "0.26.17": ("0.26.17", "exact money", "expected output"),
        "0.26.16": ("0.26.16", "worksheet", "coach", "apply", "rename"),
        "0.26.15": ("0.26.15", "self-check", "warm-up"),
        "0.26.14": ("0.26.14", "guided study", "math foundations", "legacy", "library videos"),
        "0.26.9": ("0.26.9", "radio syntea", "recall", "most appeared", "lh-exam-table"),
        "0.25.10": ("neon", "spoken", "exam_phrasing", "search", "gemini live", "0.25.10"),
        "0.25.9": ("symref", "unbalanced", "semantic", "rebalanced", "method_cards", "0.25.9"),
        "0.25.8": ("mathml", "symbol_reference", "tricky", "search-guide", "voice-sessions", "0.25.8"),
        "0.25.7": ("statistics", "multivariate", "chebyshev", "jensen", "0.25.7"),
        "0.25.6": ("l'hopital", "improper", "continuity", "paced", "0.25.6"),
        "0.25.4": ("units 1–5", "formulas", "how_to_guides", "get_study_section", "search_study_guide", "0.25.4"),
        "0.25.3": ("unit 0", "recognition", "alternative", "exam-phrasing", "0.25.3"),
        "0.24.3": ("completed assessment", "passed module", "credit", "0.24.3"),
        "0.23.6": ("guided study", "tutor", "warm up", "selectors", "0.23.6"),
        "0.23.0": ("study loop", "multiple select", "matching", "ordering", "radio"),
        "0.13.12": ("slides without narration", "silent", "no tutor turn", "measured", "the video kind alone"),
        "0.13.11": ("learner stand-in", "docs/media_writing_rules.md", "the whole course", "kokoro", "argparse"),
        "0.13.10": ("docs/animation.md", "explainer_video.py", "svg_inline", "seconds_each", "stale"),
        "0.13.9": ("docs/animation.md", "rc=0", "video-model", "the owner", "stale"),
        "0.13.8": ("motion.py", "sips", "video_model_only", "defaults to false", "boolean"),
        "0.13.7": ("minutes", "mathematical notation", "mathml", "harness"),
        "0.13.6": ("the create menu can choose the model", "always-on", "like", "shadow"),
        "0.13.5": ("look: pointed figure", "pure function", "dom"),
        "0.13.4": ("gibberish", "pointed figure", "transcript", "danger", "sohee"),
        "0.13.3": ("session-folders.json", "22 folders", "9", "err_aborted", "queued"),
        "0.13.2": ("how many", "shape", "let the tutor decide", "deck_size", "diagram_kind"),
        "0.13.1": ("http-free", "learning-protocol/scripts", "probe", "subprocess", "urlopen("),
        "0.13.0": ("look", "deck sizes", "diagram", "labelled figure", "nothing chosen"),
        "0.12.1": ("card", "append", "signature", "comfortable"),
        "0.12.0": ("comfyui", "endpoint", "workflow", "model_id_verified"),
        "0.11.0": ("dia", "one pass", "no voice pair", "english only"),
        "0.10.0": ("caption", "word-timed", "cue windows", "aligner"),
        "0.9.1": ("remembered", "retry", "create"),
        "0.9.0": ("styles", "remembered", "per scene", "one model load"),
        "0.8.1": ("qwen3", "serena", "fallback", "one click"),
        "0.8.0": ("customize", "length", "style", "learning styles"),
        "0.7.0": ("voxcpm2", "48 khz", "instruct", "segments"),
        "0.6.0": ("higgs", "codec", "temperature", "reference clip"),
        "0.5.0": ("qwen3", "style direction", "--instruct", "german"),
    }
    for version, needles in gates.items():
        entry = _entry(entries, version).lower()
        for needle in needles:
            assert needle in entry, f"the {version} entry does not mention {needle!r}"


def test_each_older_entry_still_reports_its_own_round():
    """The historical gates, each pinned by name to the entry it belongs to (0.3.2 and below)."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entries = re.split(r"^## ", text, flags=re.M)
    r24 = _entry(entries, "0.3.2")
    assert _entry_tags(r24, r"\((R24|R2 (?:G\d+|B2S))\)") == sorted(
        "R24" if item == "R24" else "R2 " + item for item in R2_ITEMS)
    assert _entry_tags(_entry(entries, "0.3.1"), r"\(R22 (F\d+a?)\)") == sorted(R22_ITEMS)
    assert _entry_tags(_entry(entries, "0.3.0"), r"\(R17 (K\d+)\)") == sorted(R17_ITEMS)
    assert "0.2.0" in [e.split()[0] for e in entries], "the 0.2.0 entry is kept below"
    # The changelog is newest first, which is what makes the release gate's entries[1] meaningful.
    versions = [entry.split()[0] for entry in entries[1:] if entry.split()]
    assert versions == sorted(versions, key=lambda value: [int(part) for part in value.split(".")],
                              reverse=True), versions[:6]
