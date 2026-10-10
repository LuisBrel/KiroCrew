"""K5: concurrent first study reads must migrate the legacy sessions exactly once.

The GUI's first page load sends several ``/api/study/...`` reads at once to the
one ThreadingHTTPServer, and every one of them calls
``service.ensure_legacy_migration`` before anything else. Unserialised, each
caller saw no ``migration.json`` yet, re-read every course and migrated; on
Windows their ``os.replace`` onto the same file collided (WinError 5), which the
route surfaced as HTTP 503 on the study timer. The fix serialises the function:
a second caller waits, then finds the record already written.
"""
import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import service  # noqa: E402
import study_timer  # noqa: E402

THREADS = 8
ROUNDS = 6


class SlowHub:
    """A fake hub whose ``resume`` takes long enough for every caller to arrive."""

    def __init__(self):
        self.calls = 0
        self._count = threading.Lock()

    def resume(self, course):
        with self._count:
            self.calls += 1
        time.sleep(0.005)
        return {"progress": {"sessions": [{"id": f"s-{course}", "started_at": "2026-09-14T01:34:24Z"}]}}


def _race(data_dir):
    hub = SlowHub()
    barrier = threading.Barrier(THREADS)
    errors, records = [], []
    real = study_timer.migrate_legacy
    migrations = []

    def counting(*args, **kwargs):
        migrations.append(1)
        return real(*args, **kwargs)

    def go():
        barrier.wait()
        try:
            records.append(service.ensure_legacy_migration(hub))
        except Exception as exc:  # the assertion below names it
            errors.append(f"{type(exc).__name__}: {exc}")

    with patch.object(study_timer, "_app_data", lambda: data_dir), \
            patch.object(study_timer, "migrate_legacy", counting):
        threads = [threading.Thread(target=go) for _ in range(THREADS)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(60)
        on_disk = study_timer.read_migration()
    return errors, records, migrations, on_disk, hub


def test_k5_concurrent_first_reads_migrate_exactly_once(tmp_path):
    for rnd in range(ROUNDS):
        data_dir = tmp_path / f"round-{rnd}"
        data_dir.mkdir()
        errors, records, migrations, on_disk, hub = _race(data_dir)
        assert errors == [], errors
        assert len(migrations) == 1, f"round {rnd}: migrated {len(migrations)} times"
        assert hub.calls == len(service.COURSES), f"round {rnd}: {hub.calls} course reads"
        assert len(records) == THREADS
        assert {r["applied_at"] for r in records} == {on_disk["applied_at"]}
        assert on_disk["count"] == len(service.COURSES)


def test_k5_an_applied_migration_is_returned_without_rereading_courses(tmp_path):
    errors, records, migrations, on_disk, hub = _race(tmp_path)
    assert errors == [] and len(migrations) == 1
    again = SlowHub()
    with patch.object(study_timer, "_app_data", lambda: tmp_path):
        assert service.ensure_legacy_migration(again) == on_disk
    assert again.calls == 0
