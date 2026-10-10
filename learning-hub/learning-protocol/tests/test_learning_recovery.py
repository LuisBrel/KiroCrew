import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import learning_recovery as recovery
from tests.host_caps import symlink_to

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve(); self.source = self.root / "source.txt"
        self.source.write_text("exact learner evidence")
        self.plan = {"entries": [{"source": str(self.source), "archive": "state/course/evidence.txt"}], "gaps": ["off-device"]}
        self.bundle = self.root / "backup.zip"

    def test_roundtrip_retains_bytes_and_never_overwrites(self):
        result = recovery.create(self.plan, self.bundle)
        self.assertEqual(result["files"], 1)
        dest = self.root / "restored"
        receipt = recovery.restore_sandbox(self.bundle, dest)
        self.assertTrue(receipt["hashes_verified"])
        self.assertEqual((dest / "state/course/evidence.txt").read_bytes(), self.source.read_bytes())
        with self.assertRaises(FileExistsError): recovery.restore_sandbox(self.bundle, dest)
        with self.assertRaises(FileExistsError): recovery.create(self.plan, self.bundle)
        self.assertEqual(self.source.read_text(), "exact learner evidence")

    def test_rejects_source_and_destination_symlinks(self):
        link = self.root / "linked"; symlink_to(link, self.source)
        self.plan["entries"][0]["source"] = str(link)
        with self.assertRaises(ValueError): recovery.create(self.plan, self.bundle)
        folder = self.root / "redirect"; symlink_to(folder, self.root, target_is_directory=True)
        with self.assertRaises(ValueError): recovery.restore_sandbox(self.bundle, folder / "new")

    def test_rejects_unsafe_and_duplicate_plan_names(self):
        for name in ["../escape", "/absolute", "x//y", "x/./y", "recovery-manifest.json", "restore-receipt.json"]:
            self.plan["entries"][0]["archive"] = name
            with self.assertRaises(ValueError): recovery.create(self.plan, self.bundle)
        self.plan["entries"][0]["archive"] = "valid"
        self.plan["entries"] *= 2
        with self.assertRaises(ValueError): recovery.create(self.plan, self.bundle)

    def test_rejects_tampered_payload_and_extra_entry(self):
        recovery.create(self.plan, self.bundle)
        with zipfile.ZipFile(self.bundle) as z: manifest = json.loads(z.read("recovery-manifest.json"))
        bad = self.root / "bad.zip"
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("state/course/evidence.txt", b"tampered")
            z.writestr("recovery-manifest.json", json.dumps(manifest))
        with self.assertRaises(ValueError): recovery.restore_sandbox(bad, self.root / "new")
        self.assertFalse((self.root / "new").exists())

    def test_bounded_size_and_storage(self):
        with patch.object(recovery, "MAX_BYTES", 1):
            with self.assertRaises(ValueError): recovery.create(self.plan, self.bundle)
        with patch.object(recovery.shutil, "disk_usage") as disk:
            disk.return_value.free = 0
            with self.assertRaises(ValueError): recovery.create(self.plan, self.bundle)
        self.assertFalse(self.bundle.exists())

    def test_changed_bundle_cannot_expand_past_verified_file_size(self):
        recovery.create(self.plan, self.bundle)
        verified = recovery.verify(self.bundle)
        with zipfile.ZipFile(self.bundle, "w") as z:
            z.writestr("state/course/evidence.txt", b"x" * 100)
            z.writestr("recovery-manifest.json", json.dumps(verified))
        with patch.object(recovery, "verify", return_value=verified):
            with self.assertRaises(ValueError): recovery.restore_sandbox(self.bundle, self.root / "changed")
        self.assertFalse((self.root / "changed/restore-receipt.json").exists())

    def test_rejects_archive_traversal(self):
        with zipfile.ZipFile(self.bundle, "w") as z:
            z.writestr("../escape", "bad")
            z.writestr("recovery-manifest.json", "{}")
        with self.assertRaises(ValueError): recovery.restore_sandbox(self.bundle, self.root / "new")
        self.assertFalse((self.root / "new").exists())

if __name__ == "__main__": unittest.main()
