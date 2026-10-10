"""Offline tests for cross-run dedupe (engine/brief/history.py)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from engine.brief.history import canonical_key, compare_with_history, load_history  # noqa: E402

UTC = timezone.utc
NOW = datetime(2026, 10, 1, 21, 0, tzinfo=UTC)
A = {"title": "Story A", "summary": "same", "source_ref": "https://ex.org/a?utm_source=x"}
B = {"title": "Story B", "summary": "b", "source_ref": "https://ex.org/b"}


def _write_run(out_dir: Path, name: str, when: datetime, news: list[dict]) -> None:
    payload = {"generated_at": when.isoformat(), "brief": {"news": news}}
    (out_dir / name).write_text(json.dumps(payload), encoding="utf-8")


class _Runner:
    """Mimics run_brief.main: load history, compare, store only what was shown."""

    def __init__(self, out_dir: Path) -> None:
        self.out_dir = out_dir

    def run(self, name: str, when: datetime, current: list[dict]) -> list[dict]:
        history = load_history(self.out_dir, now=when)
        visible, _changes = compare_with_history(current, history)
        _write_run(self.out_dir, name, when, visible)
        return visible


class FlipFlopRegressionTest(unittest.TestCase):
    def test_unchanged_story_stays_hidden_on_the_third_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner = _Runner(Path(tmp))
            first = runner.run("2026-09-29-briefing.json", NOW - timedelta(days=2), [A])
            second = runner.run("2026-09-30-briefing.json", NOW - timedelta(days=1), [A])
            third = runner.run("2026-10-01-briefing.json", NOW, [A])
        self.assertEqual([i["change_status"] for i in first], ["new"])
        self.assertEqual(second, [])
        # With only the previous run as the basis, A was absent from run 2's
        # file and came back as "new" here.
        self.assertEqual(third, [])

    def test_changed_summary_is_shown_as_updated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner = _Runner(Path(tmp))
            runner.run("2026-09-30-briefing.json", NOW - timedelta(days=1), [A])
            shown = runner.run("2026-10-01-briefing.json", NOW, [dict(A, summary="new detail"), B])
        self.assertEqual({i["title"]: i["change_status"] for i in shown}, {"Story A": "updated", "Story B": "new"})


class WindowTests(unittest.TestCase):
    def test_runs_older_than_the_window_do_not_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            _write_run(out, "old.json", NOW - timedelta(days=9), [A])
            visible, changes = compare_with_history([A], load_history(out, now=NOW))
        self.assertEqual([i["change_status"] for i in visible], ["new"])
        self.assertEqual(changes["basis"], "first retained run")

    def test_earlier_same_slot_run_today_counts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            _write_run(out, "2026-10-01-briefing.json", NOW - timedelta(hours=3), [A])
            visible, _ = compare_with_history([A], load_history(out, now=NOW))
        self.assertEqual(visible, [])

    def test_naive_and_aware_stamps_mix_and_bad_files_are_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            naive = (NOW - timedelta(days=1)).astimezone().replace(tzinfo=None)
            (out / "naive.json").write_text(json.dumps({"generated_at": naive.isoformat(),
                                                        "brief": {"news": [A]}}), encoding="utf-8")
            _write_run(out, "aware.json", NOW - timedelta(days=2), [B])
            (out / "broken.json").write_text("{not json", encoding="utf-8")
            (out / "candidates.json").write_text(json.dumps({"generated_at": NOW.isoformat(), "candidates": []}),
                                                 encoding="utf-8")
            history = load_history(out, now=NOW)
        self.assertEqual([path.name for _s, path, _d in history], ["aware.json", "naive.json"])

    def test_tracking_parameters_do_not_make_a_new_story(self) -> None:
        self.assertEqual(canonical_key(A), canonical_key(dict(A, source_ref="https://ex.org/a/")))


if __name__ == "__main__":
    unittest.main()
