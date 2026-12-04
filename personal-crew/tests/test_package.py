"""Package contract for the Personal Crew app: manifest, resources and moved-code wiring."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))
# linkedin was merged into ego-browser on 2026-10-01 (round 9) and is no longer a skill name.
SKILL_NAMES = {"ai-radar", "apple", "briefing", "date-planner", "ego-browser", "google-workspace", "household-finance", "i-have-adhd", "life-os", "opportunity-alerts", "personal-protocol", "project-portfolio", "session-hygiene", "trip-planner", "travel-scan", "voice-brief",
               "session-folders",  # session-folders: W's setup skill (setup/session-folders), round 13
               "personal-crew"}  # personal-crew: the conductor's own skill (skills/personal-crew), r15 G6
MAX_TEXT_BYTES = 2 * 1024 * 1024
# Bundled verbatim from the agents repository: a sealed release plus dated receipts
# that record the absolute paths they were produced at. Not edited here.
BUNDLED_TREE = ROOT / "personal-protocol"
# KiroCrew's installer writes this one file into the app folder at install and
# update time, recording where the app was installed from — an absolute path.
# It is local install state, not shipped text, so the home-path rule does not apply.
INSTALL_STATE = ROOT / "installed.json"


def front_matter(path: Path) -> dict[str, str]:
    """Top-level keys of a SKILL.md/SOP front-matter block (folded values joined)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    out: dict[str, str] = {}
    key = None
    for line in lines[1:end]:
        match = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if match:
            key, value = match.group(1), match.group(2).strip()
            out[key] = "" if value in (">", ">-", "|", "|-") else value
        elif key and line.startswith((" ", "\t")):
            out[key] = (out[key] + " " + line.strip()).strip()
    return out


def relative_inside(value: str) -> Path:
    path = Path(value)
    assert not path.is_absolute() and ".." not in path.parts, value
    return ROOT / path


def text_files():
    for path in ROOT.rglob("*"):
        if not path.is_file() or "__pycache__" in path.parts or path.stat().st_size > MAX_TEXT_BYTES:
            continue
        relative_parts = path.relative_to(ROOT).parts
        if relative_parts and relative_parts[0] == "data":
            continue
        data = path.read_bytes()
        if b"\x00" in data[:4096]:
            continue
        yield path, data.decode("utf-8", errors="replace")


class ManifestTests(unittest.TestCase):
    def test_required_fields(self) -> None:
        self.assertEqual(MANIFEST["name"], "personal-crew")
        self.assertEqual(MANIFEST["displayName"], "Personal Crew")
        self.assertRegex(MANIFEST["name"], r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
        self.assertRegex(MANIFEST["version"], r"^\d+\.\d+\.\d+$")
        self.assertTrue(MANIFEST["description"].strip())

    def test_declared_skills_exist_with_front_matter(self) -> None:
        declared = MANIFEST["skills"]
        self.assertEqual({Path(p).name for p in declared}, SKILL_NAMES)
        for value in declared:
            skill = relative_inside(value) / "SKILL.md"
            self.assertTrue(skill.is_file(), skill)
            meta = front_matter(skill)
            self.assertEqual(meta.get("name"), Path(value).name, skill)
            self.assertGreater(len(meta.get("description", "")), 40, skill)

    def test_declared_sops_and_agents_resolve(self) -> None:
        for value in MANIFEST["sops"]:
            meta = front_matter(relative_inside(value))
            self.assertTrue(meta.get("name") and meta.get("description"), value)
        for value in MANIFEST["agents"]:
            agent = json.loads(relative_inside(value).read_text(encoding="utf-8"))
            self.assertTrue(set(agent["skills"]) <= SKILL_NAMES, agent["skills"])
            self.assertEqual(agent.get("mcpServers"), {})

    def test_radar_schedules_are_host_managed_and_scoped(self) -> None:
        schedule = json.loads((ROOT / "crons" / "personal-crew-radar.schedule.json").read_text(encoding="utf-8"))
        self.assertIs(MANIFEST["permissions"]["cron"], False)
        self.assertNotIn("crons", MANIFEST)
        self.assertIn("execute_bash", MANIFEST["permissions"]["mcpTools"])
        self.assertEqual({job["id"] for job in schedule["jobs"]},
                         {"research", "youtube_uploads", "channel_discovery", "networking"})
        for job in schedule["jobs"]:
            self.assertFalse(job["enabled"])
            self.assertTrue(job["manual_review_required"])
            self.assertTrue((ROOT / job["entrypoint"].split(":", 1)[0]).is_file())
            self.assertTrue(job["schedule"])
        self.assertEqual(schedule["timezone"], "Europe/Madrid")
        self.assertNotIn("mcpServers", MANIFEST)
        self.assertTrue(MANIFEST["permissions"]["spawn"])
        # apple (and the Keychain-backed gapi) only work on macOS.
        self.assertEqual(MANIFEST["platform"]["os"], ["macos"])


class PackageHygieneTests(unittest.TestCase):
    def test_no_hardcoded_home_paths(self) -> None:
        mac_home = "/" + "Users/"
        win_home = "\\" + "Users\\"
        offenders = [
            str(path.relative_to(ROOT))
            for path, text in text_files()
            if (mac_home in text or win_home in text)
            and BUNDLED_TREE not in path.parents
            and path != INSTALL_STATE
        ]
        self.assertEqual(offenders, [])

    def test_mail_block_has_one_shipped_copy(self) -> None:
        sop = ROOT / "sops" / "mail-triage.md"
        self.assertTrue(sop.is_file())
        for skill in ("apple", "google-workspace"):
            text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("](../../sops/mail-triage.md)", text, skill)
            self.assertNotIn("MAIL_WORKFLOW.md", text, skill)
            self.assertNotIn("Use the eight buckets, report actual coverage", text, skill)

    def test_skill_links_resolve_inside_the_package(self) -> None:
        link = re.compile(r"\]\((\.\.?/[^)#\s]+)")
        missing = []
        for value in MANIFEST["skills"]:
            for path in relative_inside(value).rglob("*.md"):
                for target in link.findall(path.read_text(encoding="utf-8")):
                    if not (path.parent / target).resolve().exists():
                        missing.append(f"{path.relative_to(ROOT)} -> {target}")
        self.assertEqual(missing, [])


class GitHubPublicSkillsTests(unittest.TestCase):
    """Third-party skills live in github-public-skills/<skill>/ with a licence and UPSTREAM.md."""

    def test_every_third_party_folder_is_declared_and_documented(self) -> None:
        root = ROOT / "github-public-skills"
        folders = sorted(p.name for p in root.iterdir() if p.is_dir())
        declared = sorted(Path(v).name for v in MANIFEST["skills"] if v.startswith("github-public-skills/"))
        self.assertEqual(folders, declared)
        for name in folders:
            folder = root / name
            self.assertTrue(any(p.name.startswith(("LICENSE", "LICENCE")) for p in folder.iterdir()), name)
            upstream = (folder / "UPSTREAM.md").read_text(encoding="utf-8")
            for field in ("Upstream repository", "Pinned commit", "Licence (SPDX)", "## Local changes"):
                self.assertIn(field, upstream, name)

    def test_third_party_skills_are_not_under_skills(self) -> None:
        for value in MANIFEST["skills"]:
            if value.startswith("github-public-skills/"):
                self.assertFalse((ROOT / "skills" / Path(value).name).exists(), value)


def _load_app_paths():
    # Renamed from agents_root.py in round 13 (shared edit S3).
    path = ROOT / "skills" / "briefing" / "scripts" / "app_paths.py"
    spec = importlib.util.spec_from_file_location("personal_crew_app_paths", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BriefingAppPathsTests(unittest.TestCase):
    def test_interests_config_moved_into_the_skill(self) -> None:
        module = _load_app_paths()
        self.assertTrue(module.INTERESTS_PATH.is_file())
        self.assertEqual(module.INTERESTS_PATH, ROOT / "skills" / "briefing" / "config" / "interests.yaml")

    def test_libraries_resolve_inside_the_app(self) -> None:
        module = _load_app_paths()
        self.assertEqual(module.app_root(), ROOT)
        for name in ("agent-core", "sloplib", "source_verification"):
            self.assertTrue((ROOT / "lib" / name).is_dir(), name)

    def test_agents_checkout_variable_is_ignored(self) -> None:
        module = _load_app_paths()
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tools" / "agent-core").mkdir(parents=True)
            with mock.patch.dict(os.environ, {"AGENTS_REPO_ROOT": tmp}):
                self.assertEqual(module.app_root(), ROOT)

    def test_incomplete_lib_fails_loudly(self) -> None:
        module = _load_app_paths()
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "sloplib").mkdir()
            with mock.patch.object(module, "LIB_ROOT", Path(tmp)):
                with self.assertRaisesRegex(RuntimeError, "lib/ is incomplete: agent-core"):
                    module.app_root()


class VendoredSourceVerificationTests(unittest.TestCase):
    COPIES = (
        ROOT / "skills" / "briefing" / "scripts" / "_shared" / "source_verification.py",
        ROOT / "skills" / "date-planner" / "scripts" / "_shared" / "source_verification.py",
    )

    def test_copies_are_identical(self) -> None:
        first, second = (p.read_bytes() for p in self.COPIES)
        self.assertEqual(first, second)

    def test_copies_match_canonical_source(self) -> None:
        canonical = ROOT / "lib" / "source_verification" / "__init__.py"
        header = (
            "# Generated from personal-crew lib/source_verification/__init__.py.\n"
            "# Refresh with personal-crew lib/sync_source_verification.py.\n\n"
        )
        expected = header + canonical.read_text(encoding="utf-8")
        for copy in self.COPIES:
            self.assertEqual(copy.read_text(encoding="utf-8"), expected, copy)


if __name__ == "__main__":
    unittest.main()
