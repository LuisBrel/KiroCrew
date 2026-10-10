"""Round-2 skill fixes (2026-10-08 apps audit): native absorption, clean-room
rewrite, re-pin, v1.3.1 port, routing and skill wiring.

Offline; reads the package only. Each test names the audit finding it pins.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

APP = Path(__file__).resolve().parents[1]
URI = re.compile(r"^skill://~/\.kiro/crew/skills/software-engineering-control/([a-z0-9-]+)/SKILL\.md$")
CONDUCTOR = "software-engineering-lead-swe"
MIT_NATIVES = ("grilling", "handoff", "implement", "wait-what", "resolving-merge-conflicts", "wizard")
MATTPOCOCK_KEEP = ("code-review", "codebase-design", "diagnosing-bugs", "prototype", "tdd", "wayfinder",
                   "writing-for-agents")
V131 = "24fe0ef7737efae15c87225755e9f6f5965e4888"
LEGACY_GLOSSARY = ("If only a legacy `CONTEXT.md` exists, read it as the glossary and propose renaming it to "
                   "`GLOSSARY.md`; never keep both.")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def front_matter_name(skill_md: Path) -> str | None:
    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None
    return (yaml.safe_load(text.split("---", 2)[1]) or {}).get("name")


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = load(APP / "app.json")
        cls.by_name = {Path(rel).name: APP / rel for rel in cls.manifest["skills"]}
        cls.agents = {p.stem: load(p) for p in sorted((APP / "agents").glob("*.json"))}
        cls.roster = load(APP / "data" / "roster.v1.json")
        cls.roles = {r["id"]: r for r in cls.roster["roles"]}


class SkillUrisResolve(Fixture):
    def test_every_skill_uri_resolves_to_a_shipped_skill(self):
        """Every skill:// URI resolves under the install layout.

        KiroCrew registers each declared skill folder by its basename under
        ``<config_dir>/skills/<app>/<basename>``, so a URI resolves when exactly one
        declared folder has that basename, holds SKILL.md, and declares that name.
        """
        for agent, spec in self.agents.items():
            for uri in spec["resources"]:
                with self.subTest(agent=agent, uri=uri):
                    name = URI.match(uri).group(1)
                    folder = self.by_name.get(name)
                    self.assertIsNotNone(folder, f"{uri}: no declared skill folder named {name}")
                    self.assertTrue((folder / "SKILL.md").is_file(), uri)
                    self.assertEqual(front_matter_name(folder / "SKILL.md"), name, uri)


class NativeSkills(Fixture):
    def test_mit_derived_natives_live_under_skills_with_their_notice(self):  # absorb 6 NATIVE
        for name in MIT_NATIVES:
            with self.subTest(skill=name):
                self.assertIn(f"skills/{name}", self.manifest["skills"])
                self.assertFalse((APP / "github-public-skills" / name).exists(), "public copy must be removed")
                notice = (APP / "skills" / name / "NOTICE.md").read_text(encoding="utf-8")
                self.assertIn("Copyright (c) 2026 Matt Pocock", notice)
                self.assertIn("Permission is hereby granted, free of charge", notice)
                self.assertIn("3cca18b368ae95cdbdebbff572ccafa662551015", notice)
                self.assertIn("6acc160e4e0cd062dbbbd7a1b26ae92855edf07e", notice)
                self.assertFalse((APP / "skills" / name / "UPSTREAM.md").exists())

    def test_karpathy_guidelines_is_replaced_by_the_clean_room_skill(self):  # F1
        self.assertFalse((APP / "github-public-skills" / "karpathy-guidelines").exists())
        self.assertNotIn("karpathy-guidelines", self.by_name)
        self.assertIn("skills/coding-discipline", self.manifest["skills"])
        self.assertTrue((APP / "skills" / "coding-discipline" / "PROVENANCE.md").is_file())
        self.assertFalse((APP / "skills" / "coding-discipline" / "LICENSE").exists(),
                         "a clean-room skill carries no third-party licence")
        for path in [*(APP / "agents").glob("*.json"), APP / "data" / "roster.v1.json", APP / "app.json",
                     APP / "skills" / "software-engineering-control" / "SKILL.md"]:
            self.assertNotIn("karpathy-guidelines", path.read_text(encoding="utf-8"), path.name)

    def test_wizard_writes_no_secret_and_ships_no_shell_script(self):  # F11
        wizard = APP / "skills" / "wizard"
        self.assertEqual(sorted(p.name for p in wizard.rglob("*.sh")), [])
        command = re.compile(r"^\s*(?:\$\s*)?(?:gh\s+(?:secret|variable)\s+set|echo\s+\S+\s*>>?\s*\.env)", re.M)
        for path in wizard.rglob("*.md"):
            self.assertIsNone(command.search(path.read_text(encoding="utf-8")), path.name)
        self.assertIn("never read", (wizard / "SKILL.md").read_text(encoding="utf-8").lower())


class Pins(Fixture):
    def test_mattpocock_keep_skills_are_pinned_to_v1_3_1_and_name_the_real_base(self):  # F2, F4
        for name in MATTPOCOCK_KEEP:
            with self.subTest(skill=name):
                text = (APP / "github-public-skills" / name / "UPSTREAM.md").read_text(encoding="utf-8")
                pinned = next(line for line in text.splitlines() if line.startswith("| Pinned commit |"))
                self.assertIn(V131, pinned)
                self.assertIn("6acc160e", text, "must say what tag v1.2.3 really is")
                self.assertNotIn("records it as tag `v1.2.3`", text)

    def test_glossary_convention_is_consistent(self):  # F4: CONTEXT.md -> GLOSSARY.md
        for tree in ("skills", "github-public-skills"):
            for path in (APP / tree).rglob("*.md"):
                if path.name in ("NOTICE.md", "UPSTREAM.md"):
                    continue  # change records may name the old file
                for line in path.read_text(encoding="utf-8").splitlines():
                    if "CONTEXT.md" in line:
                        with self.subTest(path=str(path.relative_to(APP))):
                            self.assertIn(LEGACY_GLOSSARY, line)

    def test_skill_inspector_names_no_machine_path(self):  # F5
        text = (APP / "github-public-skills" / "skill-inspector" / "SKILL.md").read_text(encoding="utf-8")
        for needle in ("/tmp/", "~/.local/bin", "/tmp/scan3"):
            self.assertNotIn(needle, text)

    def test_html_report_default_loads_nothing_from_the_network(self):  # F12
        text = (APP / "github-public-skills" / "codebase-design" / "references" / "html-report.md").read_text(
            encoding="utf-8")
        default, _, optional = text.partition("## Optional CDN variant (consent required)")
        self.assertTrue(optional, "the CDN variant must stay a separate, consent-gated section")
        templates = re.findall(r"```html\n(.*?)```", default, re.S)
        self.assertGreaterEqual(len(templates), 2, "the default scaffold and the inline-SVG pattern")
        for block in templates:
            self.assertNotIn("<script", block)
            self.assertNotIn("https://", block)
        self.assertIn("default-src 'none'", templates[0])
        self.assertIn("<script", optional)
        self.assertIn("explicitly agreed", optional)


class Routing(Fixture):
    def test_conductor_skill_team_lines_match_the_roster(self):  # F7
        text = (APP / "skills" / "software-engineering-control" / "SKILL.md").read_text(encoding="utf-8")
        for role in self.roster["roles"]:
            with self.subTest(agent=role["id"]):
                line = next(l for l in text.splitlines() if l.startswith(f"- `{role['id']}` — "))
                self.assertEqual(line.split(": ", 1)[1].split(", "), role["skills"])

    def test_conductor_prompt_names_every_specialists_skills(self):  # F7
        prompt = self.agents[CONDUCTOR]["prompt"]
        for agent, role in self.roles.items():
            with self.subTest(agent=agent):
                if agent == CONDUCTOR:
                    self.assertIn("your own skills are " + ", ".join(role["skills"]), prompt)
                else:
                    line = next(l for l in prompt.splitlines() if l.startswith(f"- {agent} — "))
                    self.assertTrue(line.endswith("Skills: " + ", ".join(role["skills"]) + "."), line)

    def test_conductor_team_rule_routes_instead_of_handing_back_to_itself(self):  # F6
        prompt = self.agents[CONDUCTOR]["prompt"]
        self.assertNotIn(f"hand it back to {CONDUCTOR}", prompt)
        self.assertIn("route it to that team's conductor with tools/route_work.py", prompt)
        for agent, spec in self.agents.items():
            if agent != CONDUCTOR:
                self.assertIn(f"hand it back to {CONDUCTOR}", spec["prompt"], agent)

    def test_every_in_team_domain_has_exactly_one_specialist(self):  # F8
        reg = yaml.safe_load((APP / "library/agent-system/registries/neighbour-teams.yaml").read_text(encoding="utf-8"))
        owned = next(t["owns"] for t in reg["teams"] if t["id"] == reg["this_team"])
        mapping = self.roster["specialistDomains"]
        self.assertEqual(sorted(mapping), sorted(owned))
        self.assertTrue(set(mapping.values()) <= set(self.roles))

    def test_router_reports_the_owning_specialist(self):  # F8
        proc = subprocess.run([sys.executable, str(APP / "tools" / "route_work.py"),
                               "--domain", "api-design", "--domain", "backend-api", "--domain", "performance"],
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        decision = json.loads(proc.stdout)
        self.assertEqual(decision["verdict"], "local")
        self.assertEqual(decision["local_specialists"], {"api-design": "software-architect-swe",
                                                         "backend-api": "software-architect-swe",
                                                         "performance": "debugging-engineer-swe"})


class Wiring(Fixture):
    def test_obvious_missing_skills_are_now_loaded(self):  # F13
        expected = {
            "code-reviewer-swe": {"tdd", "security-review"},
            "database-specialist-swe": {"coding-discipline", "diagnosing-bugs"},
            "ui-engineer-swe": {"diagnosing-bugs"},
            "repo-maintainer-swe": {"coding-discipline"},
            "documentation-engineer-swe": {"coding-discipline"},
        }
        for agent, skills in expected.items():
            with self.subTest(agent=agent):
                loaded = {URI.match(u).group(1) for u in self.agents[agent]["resources"]}
                self.assertTrue(skills <= loaded, skills - loaded)


if __name__ == "__main__":
    unittest.main()
