"""Shared write helper: keep every recovery copy, even for same-second writes."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import _common as common


class FrozenDatetime(datetime):
    @classmethod
    def now(cls, tz=None): return datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)


class AtomicWriteBackupTests(unittest.TestCase):
    def test_same_second_writes_keep_distinct_backups(self):
        """The backup name used a second-granular stamp, so two writes inside one
        second shared a name and the second silently overwrote the first recovery copy.
        """
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "progress/progress.json"
            with patch.object(common, "datetime", FrozenDatetime):
                for value in (1, 2, 3):
                    common.atomic_write_json(path, {"value": value})
            backups = sorted((Path(directory) / "backups").glob("progress-*"))
            self.assertEqual(len(backups), 2, [b.name for b in backups])
            self.assertEqual(sorted(json.loads(b.read_text())["value"] for b in backups), [1, 2])
            self.assertEqual(json.loads(path.read_text())["value"], 3)
