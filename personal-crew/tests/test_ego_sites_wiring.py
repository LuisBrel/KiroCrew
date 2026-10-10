"""Wiring of the ego-browser site packs into the router, the refresh tool and the app.

These files belong to other owners, so round 9 proposed the changes as shared edits
(r9-ego-sites.md, SE-W*) instead of applying them. Each test is skipped until its edit
has landed, then holds the behaviour for good. Offline only.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "vendor-skills" / "ego-browser"
SITES = SKILL / "references" / "sites"
ROUTER_TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")
AGENT = json.loads((ROOT / "agents" / "personal-assistant.json").read_text(encoding="utf-8"))
TABLE = json.loads((SKILL / "tools" / "sites" / "tiers.json").read_text(encoding="utf-8"))


def load_refresh(skill_dir: Path = SKILL):
    path = skill_dir / "tools" / "refresh_ego_browser.py"
    spec = importlib.util.spec_from_file_location(f"pc_sites_refresh_{abs(hash(str(skill_dir)))}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


REFRESH = load_refresh()


@unittest.skipUnless("references/sites/README.md" in ROUTER_TEXT, "SE-W1 (router line) not applied yet")
class RouterSitesTests(unittest.TestCase):
    def test_router_points_at_the_index_and_stays_small(self) -> None:
        self.assertLessEqual(len((SKILL / "SKILL.md").read_bytes()), 8 * 1024)
        index = (SITES / "README.md").read_text(encoding="utf-8")
        for site in TABLE["sites"]:
            self.assertIn(f"`references/sites/{site}.md`", index, site)
            self.assertTrue((SITES / f"{site}.md").is_file(), site)


@unittest.skipUnless("references/sites" in REFRESH.PROTECTED_TREES, "SE-W4 (refresh protected list) not applied yet")
class RefreshProtectsSitesTests(unittest.TestCase):
    def test_site_packs_are_protected(self) -> None:
        for rel in ("references/sites/gmail.md", "references/sites/README.md", "tools/sites/urls.py"):
            self.assertTrue(REFRESH.is_protected(rel), rel)
        self.assertIn("references/sites/gmail.md", REFRESH.protected_digest(SKILL))

    def test_a_vendor_copy_of_a_site_pack_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "app" / "ego-browser"
            shutil.copytree(SKILL, skill, ignore=shutil.ignore_patterns("__pycache__"))
            new = Path(tmp) / "upgraded" / "ego-browser"
            shutil.copytree(SKILL, new, ignore=shutil.ignore_patterns("__pycache__", "tools"))
            (new / "SKILL.md").write_bytes((SKILL / "references" / "vendor-SKILL.md").read_bytes())
            (new / "references" / "sites" / "gmail.md").write_bytes(b"vendor wrote this\n")
            before = (skill / "references" / "sites" / "gmail.md").read_bytes()
            refresh = load_refresh(skill)
            out = io.StringIO()
            with mock.patch.object(refresh, "VENDOR_FILES", refresh.VENDOR_FILES + ("references/sites/gmail.md",)), \
                    contextlib.redirect_stdout(out):
                code = refresh.main(["--from", str(new), "--apply"], skill_dir=skill)
            self.assertEqual(code, 1, out.getvalue())
            self.assertIn("refused to write protected paths: references/sites/gmail.md", out.getvalue())
            self.assertEqual((skill / "references" / "sites" / "gmail.md").read_bytes(), before)


@unittest.skipUnless("site packs" in AGENT["prompt"], "SE-W12/13 (agent prompt) not applied yet")
class OneGmailOwnerTests(unittest.TestCase):
    def test_browser_first_everywhere(self) -> None:
        self.assertIn("every LinkedIn task", AGENT["prompt"])
        self.assertIn("gapi API fallback", AGENT["prompt"])
        sop = (ROOT / "sops" / "mail-triage.md").read_text(encoding="utf-8")
        self.assertNotIn("Google Workspace owns Gmail operations", sop)
        self.assertIn("references/sites/gmail.md", sop)
        self.assertIn("`references/sites/`", (ROOT / "AGENTS.md").read_text(encoding="utf-8"))
        gws = (ROOT / "skills" / "google-workspace" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("description: API fallback", gws)


if __name__ == "__main__":
    unittest.main()
