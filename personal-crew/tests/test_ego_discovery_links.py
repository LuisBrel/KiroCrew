"""The Ego discovery-link repair is recoverable, exact and fail-closed."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
TOOL = APP / "vendor-skills" / "ego-browser" / "tools" / "repair_discovery_links.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("pc_repair_discovery_links", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DiscoveryRepairTests(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = load_tool()
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.target = self.root / "installed" / "ego-browser"
        (self.target / "references").mkdir(parents=True)
        (self.target / "SKILL.md").write_text(
            f"---\nname: ego-browser\n---\n{self.mod.ROUTER_MARKER}\n", encoding="utf-8")
        (self.target / "references" / "vendor-SKILL.md").write_text(
            "---\nname: ego-browser\n---\nvendor\n", encoding="utf-8")
        self.vendor = self.root / "vendor" / "ego-browser"
        self.vendor.mkdir(parents=True)
        (self.vendor / "SKILL.md").write_text("---\nname: ego-browser\n---\n", encoding="utf-8")
        self.links = []
        for name in ("agents", "claude", "kiro"):
            link = self.root / "home" / f".{name}" / "skills" / "ego-browser"
            link.parent.mkdir(parents=True)
            link.symlink_to(self.vendor, target_is_directory=True)
            self.links.append(link)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_dry_run_inspection_identifies_exact_links(self) -> None:
        records = self.mod.inspect(self.links, self.target)
        self.assertEqual({record["action"] for record in records}, {"repoint"})
        self.assertEqual({record["original"] for record in records}, {str(self.vendor)})
        self.assertTrue(all(link.is_symlink() and link.resolve() == self.vendor.resolve()
                            for link in self.links))

    def test_apply_repoints_and_preserves_every_original(self) -> None:
        records = self.mod.inspect(self.links, self.target)
        result = self.mod.apply_repairs(
            records,
            backup_root=self.root / "backups",
            now=datetime(2026, 10, 27, 18, 0, tzinfo=timezone.utc),
        )
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["changed"], 3)
        for link in self.links:
            self.assertEqual(link.resolve(), self.target.resolve())
        backup = Path(result["backup"])
        manifest = json.loads((backup / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["changes"]), 3)
        for change in manifest["changes"]:
            saved = Path(change["backup"])
            self.assertTrue(saved.is_symlink())
            self.assertEqual(Path(saved).readlink(), self.vendor)
        self.assertEqual({record["action"] for record in self.mod.inspect(self.links, self.target)},
                         {"skip"})

    def test_a_real_directory_is_refused_before_any_change(self) -> None:
        occupied = self.links[0]
        occupied.unlink()
        occupied.mkdir()
        records = self.mod.inspect(self.links, self.target)
        self.assertEqual(records[0]["action"], "refuse")
        before = {link: link.readlink() if link.is_symlink() else "directory"
                  for link in self.links}
        result = self.mod.apply_repairs(records, backup_root=self.root / "backups")
        self.assertFalse(result["ok"])
        after = {link: link.readlink() if link.is_symlink() else "directory"
                 for link in self.links}
        self.assertEqual(after, before)

    def test_stale_plan_refuses_without_overwriting_other_changes(self) -> None:
        records = self.mod.inspect(self.links, self.target)
        changed_target = self.root / "other-agent-target"
        changed_target.mkdir()
        changed_link = self.links[1]
        changed_link.unlink()
        changed_link.symlink_to(changed_target, target_is_directory=True)
        result = self.mod.apply_repairs(records, backup_root=self.root / "backups")
        self.assertFalse(result["ok"])
        self.assertEqual(result["changed"], 0)
        self.assertIn("changed since inspection", result["error"])
        self.assertEqual(changed_link.resolve(), changed_target.resolve())
        self.assertEqual(self.links[0].resolve(), self.vendor.resolve())
        self.assertFalse((self.root / "backups").exists())

    def test_a_non_router_target_is_refused(self) -> None:
        broken = self.root / "broken"
        broken.mkdir()
        with self.assertRaisesRegex(ValueError, "not a usable Personal Crew router"):
            self.mod.inspect(self.links, broken)


if __name__ == "__main__":
    unittest.main(verbosity=2)
