"""Integrity tests for the Software Engineering Control app package.

These are self-contained: they read the committed package only, and they check
the properties that would silently break KiroCrew (declared-name collisions,
manifest drift, a lost agent, or a leaked secret).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
REPO = APP.parent
sys.path.insert(0, str(APP / "tools"))
import validate_kit  # noqa: E402

STANDALONE = validate_kit.is_standalone(APP)
SUFFIX = "-swe"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


class Manifest(unittest.TestCase):
    def setUp(self):
        self.manifest = load(APP / "app.json")

    def test_name_and_display(self):
        self.assertEqual(self.manifest["name"], "software-engineering-control")
        self.assertEqual(self.manifest["displayName"], "Software Engineering Control")

    def test_manifest_lists_every_agent_on_disk(self):
        listed = set(self.manifest["agents"])
        on_disk = {f"agents/{p.name}" for p in (APP / "agents").glob("*.json")}
        self.assertEqual(listed, on_disk)

    def test_readme_counts_match_the_manifest(self):
        # KiroCrew's `app enable` prints len() of the registered agents and skills, which
        # come from this manifest. A 2026-10-21 review found the README still saying 23.
        readme = (APP / "README.md").read_text(encoding="utf-8")
        enable = re.search(r"Agents registered: (\d+), Skills registered: (\d+)", readme)
        self.assertIsNotNone(enable, "README must show the expected enable output")
        self.assertEqual(int(enable.group(1)), len(self.manifest["agents"]))
        self.assertEqual(int(enable.group(2)), len(self.manifest["skills"]))
        layout = re.search(r"manifest: (\d+) agents, (\d+) skills", readme)
        self.assertEqual((int(layout.group(1)), int(layout.group(2))),
                         (len(self.manifest["agents"]), len(self.manifest["skills"])))
        self.assertIn(f"Version {self.manifest['version']} ", readme)

    def test_readme_layout_names_every_setup_file(self):
        readme = (APP / "README.md").read_text(encoding="utf-8")
        for p in sorted((APP / "setup").iterdir()):
            self.assertIn(f"`setup/{p.name}", readme, f"README layout does not name setup/{p.name}")

    def test_grants_only_the_folder_and_work_tools(self):
        # mcpTools is the install-time disclosure of the conductor's two @kirocrew-dashboard
        # verbs and the worker pair every agent reports with (0.9.0); nothing else is declared.
        # The loader does not enforce this list (check_tool_permission has no caller), so the
        # agent test below is what keeps the grants and the disclosure equal.
        self.assertEqual(self.manifest["permissions"],
                         {"network": False, "spawn": False, "cron": False,
                          "storage": False, "mcpTools": sorted(FOLDER_TOOLS | WORK_TOOLS)})

    def test_every_declared_skill_path_exists(self):
        """Every manifest skill is a real skill folder inside the app.

        The host skips a missing or escaping skill path with only a log
        warning (``kiro_crew/apps/bridges.py`` ``register_skills``), so a typo
        here silently drops the skill at install time.
        """
        skills = self.manifest["skills"]
        self.assertTrue(skills)
        self.assertEqual(len(skills), len(set(skills)), "duplicate skill path")
        names = [Path(rel).name for rel in skills]
        self.assertEqual(len(names), len(set(names)),
                         f"two skills share a folder name (the host registers by name): {names}")
        for rel in skills:
            path = (APP / rel).resolve()
            self.assertTrue(path.is_relative_to(APP.resolve()), f"{rel} escapes the app root")
            self.assertTrue(path.is_dir(), f"{rel} is not a directory")
            self.assertTrue((path / "SKILL.md").is_file(), f"{rel} has no SKILL.md")

    def test_every_shipped_skill_folder_is_declared(self):
        declared = set(self.manifest["skills"])
        for tree in ("skills",):
            root = APP / tree
            if root.is_dir():
                for child in root.iterdir():
                    if child.is_dir():
                        self.assertIn(f"{tree}/{child.name}", declared, f"{tree}/{child.name} is not declared")

    def test_no_third_party_copy_ships(self):
        """2026-10-21: every shipped skill is written here; nothing is vendored or refreshed from upstream."""
        self.assertFalse((APP / "github-public-skills").exists())
        for rel in self.manifest["skills"]:
            for name in ("LICENSE", "UPSTREAM.md", "NOTICE.md"):
                self.assertFalse((APP / rel / name).exists(), f"{rel}/{name}")
        registry = REPO / "tools" / "upstream-sources.yaml"
        if registry.is_file():
            self.assertNotIn("software-engineering-control/", registry.read_text(encoding="utf-8"))


    def test_each_skill_describes_itself_once(self):
        """2026-10-22: the description lives in SKILL.md front matter only, not in a second tool's file."""
        for rel in self.manifest["skills"]:
            self.assertFalse((APP / rel / "agents" / "openai.yaml").exists(), rel)


class AgentNaming(unittest.TestCase):
    def test_every_agent_is_suffixed(self):
        names = [load(p)["name"] for p in (APP / "agents").glob("*.json")]
        self.assertTrue(names)
        for name in names:
            self.assertTrue(name.endswith(SUFFIX), f"{name} is not {SUFFIX}-suffixed")

    def test_declared_name_matches_filename(self):
        for path in (APP / "agents").glob("*.json"):
            self.assertEqual(load(path)["name"], path.stem)

    def test_no_collision_with_sibling_teams(self):
        def declared(app):
            return {load(p)["name"] for p in (REPO / app / "agents").glob("*.json")}
        swe = declared("software-engineering-control")
        for sibling in ("apple-engineering-control", "venture-control"):
            other = declared(sibling)
            self.assertFalse(swe & other, f"agent name collision with {sibling}: {swe & other}")

    def test_control_agent_exists_and_is_the_conductor(self):
        roster = load(APP / "data" / "roster.v1.json")
        self.assertEqual(roster["conductor"], f"software-engineering-lead{SUFFIX}")
        self.assertTrue((APP / "agents" / f"software-engineering-lead{SUFFIX}.json").is_file())


class Routing(unittest.TestCase):
    def test_routing_registry_is_shipped(self):
        reg = APP / "library/agent-system/registries/neighbour-teams.yaml"
        self.assertTrue(reg.is_file())
        text = reg.read_text(encoding="utf-8")
        # A routing entry must still grant nothing.
        self.assertIn("routing_grants_no_capability: true", text)
        self.assertIn("handoff_target_must_be_host_registered: true", text)
        for neighbour in ("apple-engineering-control", "venture-control",
                          "aws-operations", "research-studio"):
            self.assertIn(neighbour, text)

    def test_every_declared_conductor_names_a_host_agent(self):
        import yaml
        reg = yaml.safe_load((APP / "library/agent-system/registries/neighbour-teams.yaml").read_text(encoding="utf-8"))
        for team in reg["teams"]:
            conductor = team.get("conductor") or {}
            if conductor.get("status") in ("declared", "chosen"):
                host_agent = conductor.get("host_agent")
                self.assertTrue(host_agent, f"{team['id']} has no host_agent")
                # Core dispatches by the agent's DECLARED name -- the app-namespaced
                # FILE (<app>--<agent>.json) is not addressable, so the value must be
                # a bare declared name, never a spec filename or a path.
                self.assertFalse(host_agent.endswith(".json") or host_agent.endswith(".md"),
                                 f"{team['id']} host_agent is a spec filename")
                self.assertNotIn("/", host_agent, f"{team['id']} host_agent is a path")

    def test_shipped_router_resolves_owners(self):
        router = APP / "tools" / "route_work.py"
        self.assertTrue(router.is_file())
        proc = subprocess.run([sys.executable, str(router), "--list-teams"],
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("apple-engineering-control", proc.stdout)

    def test_every_neighbour_routes_to_its_own_declared_conductor(self):
        import yaml
        reg = yaml.safe_load((APP / "library/agent-system/registries/neighbour-teams.yaml").read_text(encoding="utf-8"))
        by_id = {t["id"]: (t.get("conductor") or {}) for t in reg["teams"]}
        learning = by_id["learning-hub"]
        self.assertEqual(learning["status"], "declared")
        self.assertEqual(learning["agent"], "../learning-hub/agents/learning-hub-conductor.json")
        self.assertEqual(learning["host_agent"], "learning-hub-conductor")
        apple = by_id["apple-engineering-control"]
        self.assertEqual(apple["agent"], "../apple-engineering-control/agents/apple-engineering-control-conductor.json")
        self.assertEqual(apple["host_agent"], "apple-engineering-control-conductor")
        candidates = learning.get("candidates") or []
        self.assertEqual(len(candidates), 8)
        for candidate in candidates:
            self.assertIn("--", candidate["host_agent"])
            self.assertTrue(candidate["role"])
        # Every neighbour app ships its own conductor, and the registry names exactly
        # that agent -- never an older single-agent contact (R24 A2: venture-control
        # was engineering-platform-lead, aws-operations aws-agent, research-studio
        # rs-supervisor, agentic-voice-crew-bridge no-target).
        own = {
            "apple-engineering-control": "apple-engineering-control-conductor",
            "venture-control": "venture-control-conductor",
            "aws-operations": "aws-operations-conductor",
            "research-studio": "research-studio-conductor",
            "learning-hub": "learning-hub-conductor",
            "agentic-voice-crew-bridge": "agentic-voice-crew-bridge-conductor",
        }
        self.assertEqual(sorted(by_id), sorted(["software-engineering", *own]))
        for app, name in own.items():
            conductor = by_id[app]
            self.assertEqual(conductor["status"], "declared", app)
            self.assertEqual(conductor["agent"], f"../{app}/agents/{name}.json", app)
            self.assertEqual(conductor["host_agent"], name, app)
            self.assertEqual(conductor["role"], name, app)
            self.assertEqual(conductor["declared_in"], f"{app}/app.json", app)
            if not STANDALONE:  # a lone copy has no neighbour app to read
                self.assertIn(f"agents/{name}.json", load(REPO / app / "app.json")["agents"], app)

    def test_router_exit_codes_for_owner_selects_and_no_target(self):
        import tempfile
        import yaml
        router = APP / "tools" / "route_work.py"
        routed = subprocess.run([sys.executable, str(router), "--domain", "course-tutoring"],
                                capture_output=True, text=True, timeout=120)
        self.assertEqual(routed.returncode, 0, routed.stdout)
        self.assertIn("learning-hub-conductor", routed.stdout)
        # No shipped team is owner-selects any more; keep the exit-5 contract covered.
        reg = yaml.safe_load((APP / "library/agent-system/registries/neighbour-teams.yaml").read_text(encoding="utf-8"))
        for team in reg["teams"]:
            if team["id"] == "learning-hub":
                team["conductor"].update(agent=None, host_agent=None, role=None, status="owner-selects")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "neighbour-teams.yaml"
            path.write_text(yaml.safe_dump(reg), encoding="utf-8")
            owner = subprocess.run([sys.executable, str(router), "--registry", str(path), "--domain", "course-tutoring"],
                                   capture_output=True, text=True, timeout=120)
        self.assertEqual(owner.returncode, 5, owner.stdout)
        self.assertIn("owner-selection-required", owner.stdout)
        # Voice routes to its own conductor now (R24 A2) ...
        voice = subprocess.run([sys.executable, str(router), "--domain", "voice-runtime-operations"],
                               capture_output=True, text=True, timeout=120)
        self.assertEqual(voice.returncode, 0, voice.stdout)
        decision = json.loads(voice.stdout)
        self.assertEqual(decision["verdict"], "route")
        self.assertEqual(decision["routed"][0]["conductor_host_agent"], "agentic-voice-crew-bridge-conductor")
        # ... so no shipped team is no-target either; keep the exit-3 contract covered.
        reg = yaml.safe_load((APP / "library/agent-system/registries/neighbour-teams.yaml").read_text(encoding="utf-8"))
        for team in reg["teams"]:
            if team["id"] == "agentic-voice-crew-bridge":
                team["conductor"] = {"agent": None, "role": None, "status": "no-target",
                                     "note": "No agent exists; escalate to the app owner."}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "neighbour-teams.yaml"
            path.write_text(yaml.safe_dump(reg), encoding="utf-8")
            none = subprocess.run([sys.executable, str(router), "--registry", str(path),
                                   "--domain", "voice-runtime-operations"],
                                  capture_output=True, text=True, timeout=120)
        self.assertEqual(none.returncode, 3, none.stdout)
        self.assertEqual(json.loads(none.stdout)["verdict"], "escalation-required")

    def test_source_index_is_shipped_for_the_skills(self):
        # Every library skill cites docs/sources/source-index.yaml; it must resolve.
        self.assertTrue((APP / "library/docs/sources/source-index.yaml").is_file())

    def test_routing_protocol_is_shipped(self):
        self.assertIn("routed-pending", (APP / "library/agent-system/ROUTING.md").read_text(encoding="utf-8"))

    def test_dispatch_documents_the_app_scope_refusal(self):
        """The handoff must not claim an app-owned conductor can dispatch.

        Core refuses session control from an app-scoped caller even when the tool
        is granted, so this package must not present a tool grant as sufficient.
        """
        reg = (APP / "library/agent-system/registries/neighbour-teams.yaml").read_text(encoding="utf-8")
        routing = (APP / "library/agent-system/ROUTING.md").read_text(encoding="utf-8")
        for text in (reg, routing):
            self.assertIn("app-scoped", text)
            self.assertIn("@kirocrew-dashboard", text)
        self.assertIn("host conductor", routing)
        # And it must not re-introduce the declaration-only wording as if routing
        # were inert: it is executable, but the dispatch origin is constrained.
        self.assertNotIn("routing_is_declaration_only: true", reg)


class Hygiene(unittest.TestCase):
    def test_no_secret_looking_literals(self):
        pattern = re.compile(r"(api[_-]?key|secret|passphrase|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{24,}", re.I)
        for path in APP.rglob("*"):
            if path.is_file() and path.suffix in {".json", ".md", ".yaml", ".yml", ".py"}:
                self.assertIsNone(pattern.search(path.read_text(encoding="utf-8", errors="ignore")),
                                  f"possible secret in {path.relative_to(APP)}")

    def test_no_generated_output_or_caches_committed(self):
        """Generated output must not be *committed*.

        Scanning the raw working tree made the suite fail merely because running it
        writes __pycache__ for the test modules themselves. The invariant is that no
        generated artifact is tracked by Git.
        """
        listing = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z", "--", APP.name],
                                 capture_output=True, text=True, timeout=120)
        if listing.returncode != 0:
            self.skipTest("git unavailable; cannot determine tracked files")
        tracked = [entry for entry in listing.stdout.split("\0") if entry]
        for pattern in ("__pycache__", "node_modules", ".pyc", ".venv"):
            offenders = [entry for entry in tracked if pattern in entry]
            self.assertEqual(offenders, [], f"{pattern} is tracked in the package")

    def test_provenance_records_the_naming_rationale(self):
        prov = load(APP / "migration" / "source-provenance.v1.json")
        self.assertEqual(prov["agentSuffix"], SUFFIX)
        self.assertIn("collision", prov["namingRationale"].lower())
        self.assertGreater(prov["importedFileCount"], 0)

    def test_no_importer_and_no_separate_source_tree(self):
        """The 2026-10-02 unification made this tree the only source.

        A re-run of the retired importer would overwrite the curated agents, so
        neither it nor the source tree it read may come back.
        """
        self.assertFalse((APP / "tools" / "import_software_engineering.py").exists())
        self.assertFalse((REPO / "software-engineering").exists())


GATEWAY_PLACEHOLDER = re.compile(r"\{[A-Z][A-Z0-9_]*\}")
AGENT_KEYS = {"name", "description", "model", "prompt", "tools", "allowedTools", "resources", "includeMcpJson",
              "permissions", "toolsSettings"}
LOCAL_TOOLS = {"fs_read", "fs_write", "grep", "glob", "code", "execute_bash", "thinking"}
# The two sidebar-folder verbs the shared session-folders skill needs (conductor only).
FOLDER_TOOLS = {"@kirocrew-dashboard/chat_folder_tree", "@kirocrew-dashboard/chat_folder_create"}
# The worker half of the work ledger (KiroCrew's `kirocrew-work` server), granted to every agent in 0.9.0 so a
# dispatching conductor reads an expert's status as data. Same two verbs, and the same auto-approval,
# that the host's own `kirocrew-worker` carries. The conductor verbs (`work_ledger_*`) are never granted.
WORK_TOOLS = {"@kirocrew-work/work_brief", "@kirocrew-work/work_report"}
GATED = {"fs_write", "execute_bash", "@kirocrew-dashboard/chat_folder_create"}
SKILL_URI = re.compile(r"^skill://~/\.kiro/crew/skills/software-engineering-control/([a-z0-9-]+)/SKILL\.md$")
READ_ONLY_AGENTS = {"code-reviewer-swe", "database-specialist-swe", "software-engineering-lead-swe"}
CONDUCTOR = "software-engineering-lead-swe"


class AgentSpecs(unittest.TestCase):
    """Each shipped agent: minimal local tools, approval-gated writes, skills as resources."""

    @classmethod
    def setUpClass(cls):
        cls.manifest = load(APP / "app.json")
        cls.skill_names = {Path(rel).name for rel in cls.manifest["skills"]}
        cls.agents = {p.stem: load(p) for p in sorted((APP / "agents").glob("*.json"))}
        cls.roster = load(APP / "data" / "roster.v1.json")

    def test_fields_are_the_shipped_pattern(self):
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual(set(spec), AGENT_KEYS)
                self.assertEqual(spec["model"], "auto")

    def test_tools_are_local_and_minimal(self):
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                mcp = {t for t in spec["tools"] if t.startswith("@")}
                self.assertEqual(mcp, WORK_TOOLS | (FOLDER_TOOLS if name == CONDUCTOR else set()),
                                 "MCP refs: the worker pair, plus the conductor's two folder verbs")
                self.assertTrue(set(spec["tools"]) - mcp <= LOCAL_TOOLS, spec["tools"])
                self.assertIs(spec["includeMcpJson"], False, "the global mcp.json must not bleed in")
                self.assertTrue(set(spec["allowedTools"]) <= set(spec["tools"]))
                self.assertFalse(set(spec["allowedTools"]) & GATED,
                                 "writes, shell and folder creates must stay approval-gated")

    def test_every_agent_reports_to_the_conductor_ledger(self):  # 0.9.0
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertTrue(WORK_TOOLS <= set(spec["tools"]), "both verbs mounted")
                self.assertTrue(WORK_TOOLS <= set(spec["allowedTools"]),
                                "same auto-approval as the host's kirocrew-worker, so a report never stalls")
                self.assertFalse([t for t in spec["tools"] if "work_ledger" in t or t == "@kirocrew-work"],
                                 "the conductor verbs and the whole server stay out")
                prompt = spec["prompt"]
                self.assertIn("call `work_brief` first", prompt)
                self.assertIn("`work_report`", prompt)
                self.assertIn("`not_bound`", prompt, "an undispatched run must know to finish normally")
                self.assertNotIn("no MCP tools except the conductor's two sidebar-folder tools", prompt)
                self.assertIn("no MCP tools except", prompt)

    def test_conductor_runs_the_shared_folder_skill(self):
        spec = self.agents[CONDUCTOR]
        self.assertIn("skill://~/.kiro/crew/skills/software-engineering-control/session-folders/SKILL.md",
                      spec["resources"])
        for needle in ("session-folders skill", "chat_folder_create", "Never move, rename or delete"):
            self.assertIn(needle, spec["prompt"])

    def test_read_only_agents_cannot_write(self):
        for name in READ_ONLY_AGENTS:
            self.assertNotIn("fs_write", self.agents[name]["tools"], name)

    def test_skills_are_mapped_as_resources(self):
        mapped = set()
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertTrue(spec["resources"], "an agent with no skill behind it is not shipped")
                for uri in spec["resources"]:
                    match = SKILL_URI.match(uri)
                    self.assertIsNotNone(match, uri)
                    self.assertIn(match.group(1), self.skill_names, f"{uri} names an undeclared skill")
                    mapped.add(match.group(1))
        self.assertEqual(mapped, self.skill_names, "every installed skill backs at least one agent")

    def test_prompt_would_register(self):
        # The gateway renders {UPPER_CASE} placeholders only for builtins it knows and
        # refuses to register an agent that still carries one (bridges._render_shipped_agent).
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertIsNone(GATEWAY_PLACEHOLDER.search(json.dumps(spec)))
                self.assertIn("Team rules (Software Engineering Control)", spec["prompt"])

    def test_roster_matches_the_agents(self):
        roles = {r["id"]: r for r in self.roster["roles"]}
        self.assertEqual(set(roles), set(self.agents))
        self.assertEqual(self.roster["conductor"], "software-engineering-lead-swe")
        self.assertTrue(set(self.roster["defaultTeam"]) <= set(self.agents))
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual(roles[name]["tools"], spec["tools"])
                self.assertEqual([SKILL_URI.match(u).group(1) for u in spec["resources"]], roles[name]["skills"])
                for card in roles[name]["roleCards"]:
                    self.assertTrue((APP / card).is_file(), card)

    def test_conductor_knows_the_app_and_its_modes(self):
        prompt = self.agents[CONDUCTOR]["prompt"]
        for needle in ("teach-me", "build-with-me", "execute-and-report", "What this app is",
                       "Software Engineering session-folder tree", "tools/route_work.py"):
            self.assertIn(needle, prompt)
        for name, spec in self.agents.items():
            if name != CONDUCTOR:
                self.assertIn("Work in the mode your handoff names", spec["prompt"], name)

    def test_conductor_names_every_specialist(self):
        prompt = self.agents["software-engineering-lead-swe"]["prompt"]
        for name in self.agents:
            if name != "software-engineering-lead-swe":
                self.assertIn(name, prompt)


class SessionFolderContract(unittest.TestCase):
    """setup/session-folders.json: the shared schema-1 contract the installer reads."""

    @classmethod
    def setUpClass(cls):
        cls.doc = load(APP / "setup" / "session-folders.json")
        cls.agents = {load(p)["name"] for p in (APP / "agents").glob("*.json")}

    def test_schema_and_app(self):
        self.assertEqual(self.doc["schema"], 1)
        self.assertEqual(self.doc["app"], load(APP / "app.json")["name"])
        self.assertEqual(set(self.doc), {"schema", "app", "folders"})

    def test_tree_shape(self):
        folders = self.doc["folders"]
        paths = [f["path"] for f in folders]
        self.assertLessEqual(len(folders), 40)
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(folders[0], {"path": "Software Engineering", "default_agent": None})
        # The app ships its own conductor; the Conductor folder opens it, not the core kirocrew-conductor.
        self.assertIn({"path": "Software Engineering/Conductor", "default_agent": CONDUCTOR}, folders)
        for f in folders:
            with self.subTest(path=f["path"]):
                self.assertEqual(set(f), {"path", "default_agent"})
                parts = f["path"].split("/")
                self.assertTrue(all(0 < len(p) <= 100 and p == p.strip() for p in parts))
                if len(parts) > 1:
                    self.assertIn("/".join(parts[:-1]), paths, "parent folder must be declared")

    def test_one_subfolder_per_shipped_agent(self):
        allowed = self.agents | {"kirocrew-conductor", "kirocrew-worker", None}
        by_agent = {}
        for f in self.doc["folders"]:
            self.assertIn(f["default_agent"], allowed, f)
            if f["default_agent"] in self.agents:
                by_agent[f["default_agent"]] = f["path"]
        self.assertEqual(set(by_agent), self.agents)
        for agent, path in by_agent.items():
            expected = "Software Engineering/Conductor" if agent == CONDUCTOR else f"Software Engineering/{agent}"
            self.assertEqual(path, expected)

if __name__ == "__main__":
    unittest.main()
