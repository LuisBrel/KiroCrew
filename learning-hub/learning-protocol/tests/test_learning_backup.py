from contextlib import closing
import errno
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zipfile

from tests.host_caps import directory_junction, require_posix_modes, symlink_to

spec = importlib.util.spec_from_file_location("learning_backup", Path(__file__).parents[1] / "scripts/learning_backup.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        # Resolve the temp root: on macOS the temp path runs through the /var symlink
        # and learning_backup correctly rejects any symlink component, so an unresolved
        # root failed these tests with "Symlink rejected: /var" while the guard was right.
        self.root = Path(self.temp.name).resolve()
        self.protocol = self.root / "protocol"
        (self.protocol / "scripts").mkdir(parents=True)
        (self.protocol / "scripts/state_store.py").touch()
        # The backup derives its course set from the merged catalog, so the fixture
        # provides one. Deriving the fixture from the tool (not a hard-coded list) is
        # the point: the old fixed six-course tuple silently skipped the two authored
        # families (see test_every_catalog_course_is_covered).
        (self.protocol / "knowledge/learning-hub").mkdir(parents=True)
        (self.protocol / "knowledge/learning-hub/catalog.json").write_text(json.dumps(
            {"courses": [{"id": "math-analysis", "topics": [{"id": "t1"}]}], "policy": {}}))
        self.state = self.protocol / "output/learner-workspaces/learning-hub"
        self.courses = b.course_ids(self.protocol)
        for course in self.courses:
            folder = self.state / course / ".learning-state"
            (folder / "objects").mkdir(parents=True)
            (folder / "workspace.lock").touch()
            (folder / "CURRENT.json").write_text('{"generation":1}')
            (folder / "objects/one.json").write_text('{"progress":"private"}')
        self.config = self.root / "app/config.json"
        self.config.parent.mkdir()
        self.config.write_text(json.dumps(dict(protocol_root=str(self.protocol), state_root=str(self.state), learner_id="fixture", secret="MUST NOT EXPORT")))
        self.output = self.root / "output"

    def create(self, name="snapshot.zip"):
        return b.snapshot(self.config, self.output, name)

    def test_complete_state_whitelist_sqlite_and_exclusions(self):
        with closing(sqlite3.connect(self.config.parent / "publications.sqlite3")) as db, db:
            db.execute("create table proposals (title text)")
            db.execute("insert into proposals values ('reviewed concept')")
        (self.state / "tutor-workspaces").mkdir()
        (self.state / "tutor-workspaces/credentials.json").write_text("excluded")
        path = self.create()
        manifest = b.verify(path)
        # Every course the merged catalog lists must be covered - including the two
        # authored families the old hard-coded tuple omitted.
        self.assertTrue({"interdisciplinary-knowledge", "communication-business"} <= set(self.courses))
        coverage = " ".join(manifest["coverage"])
        for course in self.courses:
            self.assertIn(f"Complete StateStore regular files: {course};", coverage)
        self.assertGreaterEqual(len(manifest["files"]), 1 + 2 * len(self.courses))
        with zipfile.ZipFile(path) as archive:
            config = json.loads(archive.read("app/config.json"))
            self.assertEqual(set(config), set(b.FIELDS))
            self.assertFalse(any("tutor-workspaces" in name for name in archive.namelist()))
            target = self.root / "readback.sqlite3"
            target.write_bytes(archive.read("app/publications.sqlite3"))
            with closing(sqlite3.connect(target)) as db:
                self.assertEqual(db.execute("select title from proposals").fetchone()[0], "reviewed concept")
        require_posix_modes(self.root)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_collision_keeps_original(self):
        path = self.create()
        original = path.read_bytes()
        with self.assertRaises(FileExistsError): self.create()
        self.assertEqual(path.read_bytes(), original)

    def test_source_symlink_rejected(self):
        folder = self.state / self.courses[0] / ".learning-state"
        symlink_to(folder / "linked", self.config)
        with self.assertRaises(ValueError): self.create()
        self.assertFalse((self.output / "backups/snapshot.zip").exists())

    def test_destination_symlink_rejected(self):
        self.output.mkdir()
        symlink_to(self.output / "backups", self.config.parent)
        with self.assertRaises(ValueError): self.create()

    def test_missing_course_is_not_silent_partial_backup(self):
        (self.state / self.courses[0] / ".learning-state/CURRENT.json").unlink()
        with self.assertRaises(ValueError): self.create()

    def test_size_limit_leaves_no_published_archive(self):
        original = b.MAX_BYTES
        b.MAX_BYTES = 1024
        try:
            with self.assertRaises(ValueError): self.create()
        finally: b.MAX_BYTES = original
        self.assertFalse((self.output / "backups/snapshot.zip").exists())

    def test_tamper_rejected(self):
        path = self.create()
        altered = self.root / "altered.zip"
        with zipfile.ZipFile(path) as source, zipfile.ZipFile(altered, "w") as target:
            for name in source.namelist():
                target.writestr(name, b"changed" if name == "app/config.json" else source.read(name))
        with self.assertRaises(ValueError): b.verify(altered)

    def test_busy_store_fails_without_snapshot(self):
        from unittest.mock import patch
        with patch.object(b.portable_fs, "flock", side_effect=BlockingIOError), patch.object(b.time, "monotonic", side_effect=[0, 11]):
            with self.assertRaises(TimeoutError):
                with b.state_lock(self.state / self.courses[0] / ".learning-state/workspace.lock"): pass

    def test_safe_path_refuses_a_junction_ancestor(self):
        inner = self.root / "inner"; inner.mkdir(); (inner / "file.json").write_text("{}")
        directory_junction(self.root / "linked", inner)
        with self.assertRaisesRegex(ValueError, "Symlink rejected"): b.safe_path(self.root / "linked" / "file.json")

    def test_a_junctioned_state_folder_is_refused_not_archived(self):
        """A junction is not is_symlink(), so safe_path let it through and rglob walked into
        it: files outside the StateStore went into the backup."""
        folder = self.state / self.courses[0] / ".learning-state"
        outside = self.root / "outside"; outside.mkdir()
        (outside / "private.txt").write_text("outside the state root")
        directory_junction(folder / "linked", outside)
        with self.assertRaisesRegex(ValueError, "Symlink rejected"): self.create()
        self.assertFalse((self.output / "backups/snapshot.zip").exists())

    def test_reparse_point_source_is_refused_by_the_no_follow_open(self):
        """Defence in depth: with safe_path's component check passed (as by a swap right
        after it), the no-follow open still refuses a reparse point (ELOOP) before reading."""
        from unittest.mock import patch
        folder = self.state / self.courses[0] / ".learning-state"
        inner = self.root / "inner"; inner.mkdir()
        directory_junction(folder / "linked", inner)
        with patch.object(b.portable_fs, "path_is_link", return_value=False), \
                self.assertRaises((ValueError, OSError)) as caught:
            b.read_regular(folder / "linked")
        if os.name == "nt": self.assertEqual(getattr(caught.exception, "errno", None), errno.ELOOP)


if __name__ == "__main__": unittest.main()
