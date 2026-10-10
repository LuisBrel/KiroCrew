"""The production tabs (2.0): ui/dist/production/, moved from Video Pipeline Studio 0.3.8.

test_ui_entry.py covers the read-only views in ui/dist/*.mjs. These are the matching checks for
the moved modules, which do write (save, start, retake) and so differ in exactly one way: every
request goes through the gated door, studio_api.mjs, to the studio routes. No browser, no network.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
DIST = APP / "ui" / "dist"
PRODUCTION = DIST / "production"
MOVED = ("studio.mjs", "page.mjs", "storyboard.mjs", "compare.mjs", "history.mjs", "history_async.mjs", "history_export.mjs")
ADDED = ("run_controls.mjs", "studio_api.mjs", "tabs.mjs", "gates_review.mjs", "publish.mjs", "analytics.mjs")  # R31 G, P10, L11
HOST_MODULES = {"react", "@kirocrew/app-sdk"}
IMPORT_RE = re.compile(r"""(?:^|[;\s])(?:import|export)\s[^'"]*?from\s*['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]\s*\)""", re.M)
CSS_BLOCK = re.compile(r"const (?:CSS|NAV_CSS|COMPARE_CSS) = `(.*?)`;", re.S)
COLOR = re.compile(r"#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([^)]*\)")


def manifest():
    return json.loads((APP / "app.json").read_text(encoding="utf-8"))


def modules():
    return sorted(PRODUCTION.glob("*.mjs"))


class Production(unittest.TestCase):
    def test_the_production_folder_holds_exactly_the_moved_and_added_modules(self):
        self.assertEqual(sorted(p.name for p in PRODUCTION.iterdir()), sorted(MOVED + ADDED))

    def test_the_page_adapter_mounts_the_production_studio(self):
        page = (DIST / "page.mjs").read_text(encoding="utf-8")
        self.assertIn("import ProductionStudio from './production/studio.mjs';", page)
        self.assertIn("import * as RC from './production/run_controls.mjs';", page)
        self.assertIn("RC.loadRunCapabilities(", page)
        self.assertIn("RC.lockRunControls(slot, RC.runCapabilities())", page)
        self.assertIn("slot.addEventListener('click', stop, true);", page)
        studio = (DIST / "studio.mjs").read_text(encoding="utf-8")
        self.assertIn("navGroup('Production', [['production', prodLabel, 'video']])", studio)
        self.assertEqual([p["route"] for p in manifest()["ui"]["pages"]], ["/pipeline-studio"])
        self.assertEqual([p["entryPoint"] for p in manifest()["ui"]["pages"]], ["dist/page.mjs"])

    def test_modules_import_only_host_modules_or_relative_files(self):
        for path in modules():
            text = path.read_text(encoding="utf-8")
            for m in IMPORT_RE.finditer(text):
                spec = m.group(1) or m.group(2)
                with self.subTest(module=path.name, spec=spec):
                    if spec.startswith("./"):
                        self.assertTrue((path.parent / spec).is_file(), f"{spec} is missing")
                    else:
                        self.assertIn(spec, HOST_MODULES)

    def test_only_the_gated_door_imports_the_host_sdk(self):
        importers = sorted(p.name for p in modules() if "@kirocrew/app-sdk" in p.read_text(encoding="utf-8"))
        self.assertEqual(importers, ["studio_api.mjs"])
        users = sorted(p.name for p in modules() if re.search(r"\buseAppApi\b", p.read_text(encoding="utf-8")))
        self.assertEqual(users, ["analytics.mjs", "compare.mjs", "gates_review.mjs", "history.mjs", "page.mjs", "publish.mjs",
                                 "storyboard.mjs", "studio_api.mjs"])
        for name in ("analytics.mjs", "compare.mjs", "gates_review.mjs", "history.mjs", "page.mjs", "publish.mjs", "storyboard.mjs"):
            with self.subTest(module=name):
                self.assertIn('import { useAppApi } from "./studio_api.mjs";', (PRODUCTION / name).read_text(encoding="utf-8"))

    def test_every_request_goes_to_the_studio_routes(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_ui_model import sdk_permits
        declared = manifest()["permissions"]["api"]
        literal = re.compile(r"""["'`](/(?:api|apps)/[^"'`$\s]*)["'`]""")
        found = {}
        for path in modules():
            text = path.read_text(encoding="utf-8")
            paths = literal.findall(text)
            found[path.name] = sorted(set(paths))
            with self.subTest(module=path.name):
                self.assertEqual([p for p in paths if not sdk_permits(p, declared)], [])
                self.assertNotIn("video-pipeline-control", text)
        self.assertEqual(found, {
            "analytics.mjs": ["/apps/pipeline-studio/api/studio"],
            "compare.mjs": ["/apps/pipeline-studio/api/studio"],
            "gates_review.mjs": ["/apps/pipeline-studio/api/studio"],
            "history.mjs": ["/apps/pipeline-studio/api/studio"],
            "history_async.mjs": [],
            "history_export.mjs": ["/apps/pipeline-studio/api/studio"],
            "page.mjs": ["/apps/pipeline-studio/api/studio"],
            "publish.mjs": ["/apps/pipeline-studio/api/studio"],
            "run_controls.mjs": ["/apps/pipeline-studio/api/capabilities", "/apps/pipeline-studio/api/studio"],
            "storyboard.mjs": ["/apps/pipeline-studio/api/studio"],
            "studio.mjs": [],
            "studio_api.mjs": [],
            "tabs.mjs": [],
        })

    def test_no_html_sinks_and_no_direct_network(self):
        banned = re.compile(r"\bfetch\(|innerHTML|outerHTML|insertAdjacentHTML|dangerouslySetInnerHTML|"
                            r"document\.write|\beval\(|new Function\(|XMLHttpRequest|WebSocket\(")
        for path in modules():
            with self.subTest(module=path.name):
                self.assertEqual(banned.findall(path.read_text(encoding="utf-8")), [])

    def test_the_restyle_left_no_colour_of_the_old_palette_in_the_styles(self):
        for path in modules():
            text = path.read_text(encoding="utf-8")
            for block in CSS_BLOCK.findall(text):
                with self.subTest(module=path.name):
                    left = [c for c in COLOR.findall(block) if not re.fullmatch(r"rgba\(0,\s*0,\s*0,[^)]*\)", c)]
                    self.assertEqual(left, [])

    def test_the_app_ships_one_ui_copy(self):
        # R31 U: the src == dist proof, once. There is no ui/src, so no second copy can drift and
        # every behaviour test runs once, on ui/dist.
        self.assertEqual(sorted(p.name for p in (APP / "ui").iterdir()), ["dist"])

    def test_files_are_utf8_without_bom_and_lf(self):
        for path in [*modules(), DIST / "page.mjs", DIST / "studio.mjs", DIST / "pipeline-studio.css"]:
            with self.subTest(file=path.name):
                raw = path.read_bytes()
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
                self.assertNotIn(b"\r\n", raw)
                raw.decode("utf-8")

    def test_no_machine_paths_ship(self):
        machine = re.compile(r"[A-Za-z]:\\\\|[A-Za-z]:\\(?:Users|Program)|/Users/|/home/[a-z]")
        for path in modules():
            with self.subTest(module=path.name):
                self.assertEqual(machine.findall(path.read_text(encoding="utf-8")), [])

    @unittest.skipIf(shutil.which("node") is None, "node is needed for a syntax check")
    def test_every_module_parses(self):
        for path in modules():
            with self.subTest(module=path.name):
                proc = subprocess.run([shutil.which("node"), "--check", str(path)], capture_output=True,
                                      text=True, timeout=30)
                self.assertEqual(proc.returncode, 0, proc.stderr[-1500:])


if __name__ == "__main__":
    unittest.main()
