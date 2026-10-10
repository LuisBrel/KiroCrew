"""The shipped page bundle: present, plain ESM, read-only and free of HTML sinks.

ui/dist is the hand-authored source of the page since 1.2.0 (no build step): these
checks read those files as served. No browser and no network. The 1.1 React source
and its Vite build were deleted on 2026-10-04 (running that build overwrote
ui/dist/page.mjs with the 1.1 "Backend unreachable" page); the absence checks keep
them, and any other build that could regenerate the page, out.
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
UI = APP / "ui"
DIST = UI / "dist"
HOST_MODULES = {"react", "@kirocrew/app-sdk"}
# Deleted on 2026-10-04: the 1.1 page source and the Vite build that produced it.
DELETED_BUILD_SOURCES = ("ui/src", "ui/vite.config.ts", "ui/tsconfig.json", "ui/package.json",
                         "ui/package-lock.json")
# Anything that could rebuild ui/dist: an npm manifest (its build script) or a bundler config.
BUILD_FILES = ("package.json", "package-lock.json", "vite.config.*", "tsconfig*.json", "build.mjs")
IMPORT_RE = re.compile(r"""(?:^|[;\s])(?:import|export)\s[^'"]*?from\s*['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]\s*\)""", re.M)


def manifest():
    return json.loads((APP / "app.json").read_text(encoding="utf-8"))


def shipped():
    return sorted(DIST.glob("*.mjs"))


class Entry(unittest.TestCase):
    def test_the_declared_page_entry_exists(self):
        pages = manifest()["ui"]["pages"]
        self.assertTrue(pages)
        for page in pages:
            entry = (UI / page["entryPoint"]).resolve()
            self.assertTrue(entry.is_relative_to(UI.resolve()), page["entryPoint"])
            self.assertTrue(entry.is_file(), f"app.json names {page['entryPoint']} (under ui/) but it does not exist")

    def test_modules_import_only_host_modules_or_relative_files(self):
        self.assertTrue(shipped(), "no shipped modules")
        for path in shipped():
            text = path.read_text(encoding="utf-8")
            for m in IMPORT_RE.finditer(text):
                spec = m.group(1) or m.group(2)
                with self.subTest(module=path.name, spec=spec):
                    if spec.startswith("./"):
                        self.assertTrue((path.parent / spec).is_file(), f"{spec} is missing")
                    else:
                        self.assertIn(spec, HOST_MODULES)
                        self.assertEqual(path.name, "page.mjs", "only the adapter may import host modules")

    def test_no_literal_request_path_falls_outside_permissions_api(self):
        # The host SDK refuses a path outside app.json permissions.api before sending
        # it, so a literal "/api/status" in the bundle can never reach the backend.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_ui_model import sdk_permits
        declared = manifest()["permissions"]["api"]
        literal = re.compile(r"""["'`](/(?:api|apps)/[^"'`$\s]*)["'`]""")
        for path in shipped():
            with self.subTest(module=path.name):
                refused = [p for p in literal.findall(path.read_text(encoding="utf-8")) if not sdk_permits(p, declared)]
                self.assertEqual(refused, [])

    def test_the_page_is_read_only_and_has_no_html_sinks(self):
        banned = re.compile(r"\.(?:post|put|patch|del)\(|\bfetch\(|innerHTML|outerHTML|insertAdjacentHTML|"
                            r"document\.write|\beval\(|new Function\(")
        for path in shipped():
            with self.subTest(module=path.name):
                self.assertEqual(banned.findall(path.read_text(encoding="utf-8")), [])

    def test_files_are_utf8_without_bom(self):
        for path in [*shipped(), *DIST.glob("*.css")]:
            with self.subTest(file=path.name):
                raw = path.read_bytes()
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
                raw.decode("utf-8")

    @unittest.skipIf(shutil.which("node") is None, "node is needed for a syntax check")
    def test_every_module_parses(self):
        for path in shipped():
            with self.subTest(module=path.name):
                proc = subprocess.run([shutil.which("node"), "--check", str(path)], capture_output=True,
                                      text=True, timeout=30)
                self.assertEqual(proc.returncode, 0, proc.stderr[-1500:])

    def test_the_old_build_sources_stay_deleted(self):
        present = [rel for rel in DELETED_BUILD_SOURCES if (APP / rel).exists()]
        self.assertEqual(present, [], "the 1.1 build would overwrite ui/dist/page.mjs; edit ui/dist instead")

    def test_no_build_file_can_regenerate_the_page(self):
        found = sorted({p.relative_to(APP).as_posix() for pattern in BUILD_FILES for p in APP.rglob(pattern)
                        if "node_modules" not in p.parts})
        self.assertEqual(found, [], "ui/dist is the shipped page and has no build step")

    def test_the_shipped_page_does_not_import_the_deleted_sources(self):
        for path in shipped():
            text = path.read_text(encoding="utf-8")
            specs = [m.group(1) or m.group(2) for m in IMPORT_RE.finditer(text)]
            with self.subTest(module=path.name):
                self.assertEqual([s for s in specs if "src/" in s or s.endswith((".ts", ".tsx", ".jsx"))], [])
                self.assertNotIn("App.tsx", text)

    def test_version_matches_the_changelog(self):
        version = manifest()["version"]
        changelog = (APP / "CHANGELOG.md").read_text(encoding="utf-8")
        first = re.search(r"^## \[?(\d+\.\d+\.\d+)", changelog, re.M)
        self.assertEqual(first and first.group(1), version)


if __name__ == "__main__":
    unittest.main()
