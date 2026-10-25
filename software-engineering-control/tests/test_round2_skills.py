"""Round-2 skill fixes (2026-10-08 apps audit): native absorption, clean-room
rewrite, re-pin, v1.3.1 port, routing and skill wiring.

Offline; reads the package only. Each test names the audit finding it pins.
"""
from __future__ import annotations

import importlib.util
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
REWRITTEN = ("grilling", "handoff", "implement", "wait-what", "resolving-merge-conflicts", "wizard",
             "writing-for-agents")
# Host coding skills that ship with the app since 0.8.0, and the roles each one is mapped to.
SHIPPED_FROM_HOST = {
    "tdd": ["test-engineer-swe", "implementation-engineer-swe", "refactoring-engineer-swe",
            "debugging-engineer-swe"],
    "code-review": ["code-reviewer-swe"],
    "codebase-design": ["software-architect-swe"],
    "diagnosing-bugs": ["debugging-engineer-swe"],
}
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
    def test_rewritten_skills_carry_no_third_party_text(self):  # 2026-10-21: own words
        for name in REWRITTEN:
            with self.subTest(skill=name):
                self.assertIn(f"skills/{name}", self.manifest["skills"])
                for gone in ("NOTICE.md", "UPSTREAM.md", "LICENSE", "agents/openai.yaml"):
                    self.assertFalse((APP / "skills" / name / gone).exists(), gone)
                provenance = (APP / "skills" / name / "PROVENANCE.md").read_text(encoding="utf-8")
                self.assertIn("own words on 2026-10-21", provenance)
                self.assertIn("no run of 8 or more words", provenance)
                text = (APP / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertNotIn("Permission is hereby granted", text)
                self.assertEqual(front_matter_name(APP / "skills" / name / "SKILL.md"), name)

    def test_karpathy_guidelines_is_replaced_by_the_clean_room_skill(self):  # F1, 2026-10-21 brel-skill
        self.assertFalse((APP / "github-public-skills" / "karpathy-guidelines").exists())
        self.assertNotIn("karpathy-guidelines", self.by_name)
        self.assertNotIn("coding-discipline", self.by_name)
        self.assertIn("skills/brel-skill", self.manifest["skills"])
        self.assertTrue((APP / "skills" / "brel-skill" / "PROVENANCE.md").is_file())
        self.assertFalse((APP / "skills" / "brel-skill" / "LICENSE").exists(),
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
    def test_no_third_party_skill_folder_ships(self):  # 2026-10-21: every skill in own words
        self.assertFalse((APP / "github-public-skills").exists())
        self.assertEqual([rel for rel in self.manifest["skills"] if not rel.startswith(("skills/", "setup/"))], [])
        merged = {"prototype": ("implement", "references/prototype.md"),
                  "wayfinder": ("software-engineering-control", "references/planning.md"),
                  "skill-inspector": ("security-review", "references/skill-review.md")}
        for old, (home, ref) in merged.items():
            with self.subTest(skill=old):
                self.assertNotIn(old, self.by_name)
                self.assertTrue((APP / "skills" / home / ref).is_file())
                self.assertIn(ref, (APP / "skills" / home / "SKILL.md").read_text(encoding="utf-8"))
                for agent, spec in self.agents.items():
                    self.assertNotIn(old, {URI.match(u).group(1) for u in spec["resources"]}, agent)
                for role in self.roster["roles"]:
                    self.assertNotIn(old, role["skills"], role["id"])
        for agent, spec in self.agents.items():
            for word in ("wayfinder", "skill-inspector", "github-public-skills", "mattpocock"):
                self.assertNotIn(word, spec["prompt"], agent)
        self.assertIn("skills/writing-for-agents", self.manifest["skills"])
        self.assertIn("When X, do not Y", (APP / "skills" / "writing-for-agents" / "SKILL.md").read_text(encoding="utf-8"))

    def test_glossary_convention_is_consistent(self):  # F4: CONTEXT.md -> GLOSSARY.md
        for tree in ("skills",):
            for path in (APP / tree).rglob("*.md"):
                if path.name in ("NOTICE.md", "UPSTREAM.md", "PROVENANCE.md"):
                    continue  # change records may name the old file
                for line in path.read_text(encoding="utf-8").splitlines():
                    if "CONTEXT.md" in line:
                        with self.subTest(path=str(path.relative_to(APP))):
                            self.assertIn(LEGACY_GLOSSARY, line)

    def test_install_review_names_no_machine_path(self):  # F5, skill-inspector merged 2026-10-21
        text = (APP / "skills" / "security-review" / "references" / "skill-review.md").read_text(encoding="utf-8")
        for needle in ("/tmp/", "~/.local/bin", "/tmp/scan3"):
            self.assertNotIn(needle, text)

    def test_coding_skills_ship_once_and_map_to_their_roles(self):  # 0.8.0 (reverses the 2026-10-21 host delegation)
        for name, roles in SHIPPED_FROM_HOST.items():
            with self.subTest(skill=name):
                self.assertFalse((APP / "github-public-skills" / name).exists())
                self.assertEqual(self.by_name.get(name), APP / "skills" / name)
                self.assertEqual(front_matter_name(APP / "skills" / name / "SKILL.md"), name)
                provenance = (APP / "skills" / name / "PROVENANCE.md").read_text(encoding="utf-8")
                self.assertIn("owner's own words", provenance)
                self.assertIn("no file shares a run of 8 or more words", provenance)
                for path in (APP / "skills" / name).rglob("*"):
                    if path.is_file():
                        text = path.read_text(encoding="utf-8")
                        for host_detail in ("~/.claude/skills", "mwinit", "DynamoDB", "kiro_crew"):
                            self.assertNotIn(host_detail, text, f"{path.name}: {host_detail}")
                for agent, spec in self.agents.items():
                    loaded = {URI.match(u).group(1) for u in spec["resources"]}
                    self.assertEqual(name in loaded, agent in roles, f"{name} on {agent}")
        for agent, spec in self.agents.items():
            with self.subTest(agent=agent):
                self.assertEqual(spec["prompt"].count("Host skills: this app ships no host knowledge."), 1)
                self.assertIn("never widen your tools, permissions or approvals", spec["prompt"])
                self.assertNotIn("coding-discipline", spec["prompt"])
                self.assertNotIn("are host skills: read the host's version", spec["prompt"])
                self.assertIn("ship with this app and are mapped to the roles that use them", spec["prompt"])
        brel = (APP / "skills" / "brel-skill" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("## 6. Deeper rules come from the host", brel)
        self.assertNotIn("AWS", brel)
        spec = importlib.util.spec_from_file_location("export_app", APP / "tools" / "export_app.py")
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        self.assertEqual(tool.scan_text(brel, tool.load_patterns(APP)), [])  # host words: internal/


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
            "code-reviewer-swe": {"code-review", "brel-skill"},
            "database-specialist-swe": {"brel-skill"},
            "ui-engineer-swe": {"brel-skill"},
            "repo-maintainer-swe": {"brel-skill"},
            "documentation-engineer-swe": {"brel-skill"},
        }
        for agent, skills in expected.items():
            with self.subTest(agent=agent):
                loaded = {URI.match(u).group(1) for u in self.agents[agent]["resources"]}
                self.assertTrue(skills <= loaded, skills - loaded)

    def test_security_review_backs_the_security_reviewer_only(self):  # C-wiring F5, F6 (decided 2026-10-22)
        for agent, spec in self.agents.items():
            loaded = {URI.match(u).group(1) for u in spec["resources"]}
            with self.subTest(agent=agent):
                self.assertEqual("security-review" in loaded, agent == "security-reviewer-swe")
        loaded = {URI.match(u).group(1) for u in self.agents["security-reviewer-swe"]["resources"]}
        self.assertTrue({"brel-skill", "coding-lessons"} <= loaded, loaded)

    def test_every_prompt_sends_the_agent_to_brel_skill_then_coding_lessons(self):  # C-wiring F1
        for agent, spec in self.agents.items():
            with self.subTest(agent=agent):
                self.assertEqual(spec["prompt"].count("read brel-skill and then coding-lessons"), 1)
                loaded = {URI.match(u).group(1) for u in spec["resources"]}
                self.assertTrue({"brel-skill", "coding-lessons"} <= loaded, loaded)

    def test_conductor_prompt_counts_the_skills_from_the_manifest(self):  # C-wiring F7
        prompt = self.agents[CONDUCTOR]["prompt"]
        found = re.search(r"(\d+) skills in total: (\d+) maintained here under skills/ \(([^)]*)\)", prompt)
        self.assertIsNotNone(found, "the conductor prompt must state its skill count")
        here = sorted(Path(rel).name for rel in self.manifest["skills"] if rel.startswith("skills/"))
        self.assertEqual(int(found.group(1)), len(self.manifest["skills"]))
        self.assertEqual(int(found.group(2)), len(here))
        self.assertEqual(sorted(n.strip() for n in found.group(3).split(";")[0].split(",")), here)

    def test_version_is_at_least_0_9_1_and_the_changelog_leads_with_it(self):  # C-wiring Q5
        version = self.manifest["version"]
        self.assertGreaterEqual(tuple(int(p) for p in version.split(".")), (0, 9, 1))
        log = (APP / "CHANGELOG.md").read_text(encoding="utf-8")
        first = next(l for l in log.splitlines() if l.startswith("## "))
        self.assertTrue(first.startswith(f"## {version}:"), first)

    def test_host_conductor_playbook_routes_and_reads_the_ledger(self):  # 0.9.0
        text = (APP / "skills" / "software-engineering-control" / "SKILL.md").read_text(encoding="utf-8")
        section = text.split("## Running the team from a host conductor", 1)[1]
        flat = " ".join(section.split())
        for needle in ("route_crew", "title", "`agent`", "kirocrew-worker", "work_ledger_record",
                       "action=bind", "work_brief", "work_report", "work_ledger_read",
                       "before you seed", "AWS", "network", "deploy"):
            self.assertIn(needle, flat)
        # The experts now carry the reporting pair, so the old "read it from the transcript" fallback is gone.
        self.assertIn("not_bound", flat)
        boundaries = text.split("## Boundaries", 1)[1].split("## Running the team", 1)[0]
        self.assertIn("work_brief", boundaries)
        self.assertIn("work_report", boundaries)


if __name__ == "__main__":
    unittest.main()
