"""Venture 0.18.1: no shipped text names Learning Protocol (learning-hub was retired on 2026-11-08).

Learning Protocol lived in the learning-hub app, which was removed from this repository on 2026-11-08 and was never
installed. Ten agents' Teach me line, research-opportunity-lead, the venture-workspace skill and its native-work
reference, two research documents and the offline preview named it as the owner of learner evidence. They now say
the learner confirms that evidence and no agent awards mastery. No tool, permission, agent or skill changed.

Venture 0.18.2: the newest release test pins the version and the counts (test_v0182_manifest.py); VERSION here is
the release these checks belong to.
"""

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.18.1"
TEACH = ("Teach me: explain one concept, assign a bounded task, review the actual attempt and record learner "
         "evidence only as a proposal the learner confirms, never self-awarding mastery.")
RETIRED = re.compile(r"learning[- ]protocol|learning-hub", re.I)
SKIP_DIRS = {"node_modules", "__pycache__", ".pytest_cache", ".team-candidates", "tests"}
# Dated records that say what changed and why: this change log and the migration edit ledger.
RECORDS = {"CHANGELOG.md", "company/single-package-migration.v1.json"}


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_changelog_keeps_the_0181_entry():
    assert VERSION in re.findall(r"^## (\S+)", text("CHANGELOG.md"), re.M)


def test_ten_teach_me_lines_say_the_learner_confirms():
    agents = [read(p) for p in read("app.json")["agents"]]
    assert sum(TEACH in a["prompt"] for a in agents) == 10


def test_no_shipped_file_names_the_retired_learning_app():
    # Tests are skipped (some fixtures use learning-hub as an arbitrary owner string), and so are the RECORDS.
    hits = []
    for top, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            path = Path(top) / name
            rel = path.relative_to(ROOT).as_posix()
            if rel in RECORDS:
                continue
            try:
                body = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if RETIRED.search(body):
                hits.append(rel)
    assert hits == []
