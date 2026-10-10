"""Phase 8 studio team: studio-director, 16 role agents, their skills and the sidebar folders.

Design source: the R26 production-team proposal (17 roles, 9 Luis gates) as decided
on 2026-10-06 (DL9-DL12: keep the `Pipeline Studio` root, allow per-project folders,
a separate studio-director, a flat `Pipeline Studio/studio-<role>` sidebar). The
skill count is 33: the proposal's 34 minus the gpt-researcher reference skill,
which the content-studio plan's ruling X9 drops.

Offline; reads files only. Every expectation below is written out by hand, so a
change to an agent's tools, skills, gates or folders must change this file too.
"""
from __future__ import annotations

import importlib.util
import json
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
APP_ID = "pipeline-studio"
CONDUCTOR = "pipeline-studio-conductor"
DIRECTOR = "studio-director"
ROLES = (
    "studio-showrunner", "studio-researcher", "studio-writer", "studio-storyboard",
    "studio-art-director", "studio-character-designer", "studio-shot-designer",
    "studio-generation-operator", "studio-vfx", "studio-voice", "studio-sound",
    "studio-editor", "studio-continuity-qa", "studio-rights-provenance",
    "studio-packaging", "studio-channel-manager",
)
STUDIO = (DIRECTOR,) + ROLES

READ = ["fs_read", "grep", "glob", "thinking"]
WORK = ["@kirocrew-work/work_brief", "@kirocrew-work/work_report"]
DRAFTER = READ + WORK + ["fs_write"]
DRAFTER_ALLOWED = READ + WORK
RESEARCH = DRAFTER + ["web_search", "web_fetch"]
RIGHTS = DRAFTER + ["web_fetch"]

# agent -> (tools, allowedTools). The fewest tools each role needs: every write,
# session start, session message, folder create and web call asks first.
EXPECTED_TOOLS = {
    CONDUCTOR: (
        ["fs_read", "fs_write", "grep", "glob", "thinking", "execute_bash",
         "@kirocrew-dashboard/chat_folder_tree", "@kirocrew-dashboard/chat_folder_create"],
        ["fs_read", "grep", "glob", "thinking", "@kirocrew-dashboard/chat_folder_tree"],
    ),
    DIRECTOR: (
        READ + ["@kirocrew-work/work_ledger_read", "@kirocrew-work/work_ledger_record",
                "@kirocrew-dashboard/session_create", "@kirocrew-dashboard/session_send",
                "@kirocrew-dashboard/chat_folder_tree", "@kirocrew-dashboard/chat_folder_create"],
        READ + ["@kirocrew-work/work_ledger_read", "@kirocrew-work/work_ledger_record",
                "@kirocrew-dashboard/chat_folder_tree"],
    ),
    "studio-showrunner": (DRAFTER, DRAFTER_ALLOWED),
    "studio-researcher": (RESEARCH, DRAFTER_ALLOWED),
    "studio-writer": (DRAFTER, DRAFTER_ALLOWED),
    "studio-storyboard": (DRAFTER, DRAFTER_ALLOWED),
    "studio-art-director": (DRAFTER, DRAFTER_ALLOWED),
    "studio-character-designer": (DRAFTER, DRAFTER_ALLOWED),
    "studio-shot-designer": (DRAFTER, DRAFTER_ALLOWED),
    "studio-generation-operator": (DRAFTER, DRAFTER_ALLOWED),
    "studio-vfx": (DRAFTER, DRAFTER_ALLOWED),
    "studio-voice": (DRAFTER, DRAFTER_ALLOWED),
    "studio-sound": (DRAFTER, DRAFTER_ALLOWED),
    "studio-editor": (DRAFTER, DRAFTER_ALLOWED),
    "studio-continuity-qa": (DRAFTER, DRAFTER_ALLOWED),
    "studio-rights-provenance": (RIGHTS, DRAFTER_ALLOWED),
    "studio-packaging": (DRAFTER, DRAFTER_ALLOWED),
    "studio-channel-manager": (DRAFTER, DRAFTER_ALLOWED),
}

COMMON = ["studio-handoff-contract", "model-first-policy", "approval-gates"]
EXPECTED_SKILLS = {
    CONDUCTOR: ["session-folders"],
    DIRECTOR: COMMON + ["production-conductor", "pipeline-operations", "project-folders",
                        "production-sop-youtube"],
    "studio-showrunner": COMMON + ["format-bible", "idea-slate"],
    "studio-researcher": COMMON + ["source-research", "fact-check-ledger", "genai-ethics-nonfiction"],
    "studio-writer": COMMON + ["script-formats"],
    "studio-storyboard": COMMON + ["storyboard-shotlist"],
    "studio-art-director": COMMON + ["look-bible", "prompt-coherence"],
    "studio-character-designer": COMMON + ["character-reference-sheets"],
    "studio-shot-designer": COMMON + ["shot-spec"],
    "studio-generation-operator": COMMON + ["pipeline-operations", "model-matrix",
                                            "same-prompt-compare", "retake-protocol"],
    "studio-vfx": COMMON + ["vfx-compositing"],
    "studio-voice": COMMON + ["voice-and-captions"],
    "studio-sound": COMMON + ["sound-and-music"],
    "studio-editor": COMMON + ["edit-and-finish"],
    "studio-continuity-qa": COMMON + ["av-review"],
    "studio-rights-provenance": COMMON + ["genai-provenance-log", "disclosure-check",
                                          "genai-ethics-nonfiction"],
    "studio-packaging": COMMON + ["packaging-and-metadata"],
    "studio-channel-manager": COMMON + ["pipeline-distribution-planning", "publish-request", "analytics-readout"],
}

# The 31 skill directories this team ships under skills/. pipeline-operations is
# owned by the run-path work and session-folders lives in setup/.
TEAM_SKILLS = (
    "studio-handoff-contract", "model-first-policy", "approval-gates", "production-conductor",
    "project-folders", "production-sop-youtube", "format-bible", "idea-slate", "source-research",
    "fact-check-ledger", "genai-ethics-nonfiction", "script-formats", "storyboard-shotlist",
    "look-bible", "prompt-coherence", "character-reference-sheets", "shot-spec", "model-matrix",
    "same-prompt-compare", "retake-protocol", "vfx-compositing", "voice-and-captions",
    "sound-and-music", "edit-and-finish", "av-review", "genai-provenance-log", "disclosure-check",
    "packaging-and-metadata", "pipeline-distribution-planning", "publish-request", "analytics-readout",
)
RUN_PATH_SKILL = "pipeline-operations"
SKILL_DIRS = {name: APP / "skills" / name for name in TEAM_SKILLS + (RUN_PATH_SKILL,)}
SKILL_DIRS["session-folders"] = APP / "setup" / "session-folders"

# The nine Luis gates, by the exact label every prompt and the approval-gates skill use.
GATES = {
    "G1": "G1 Greenlight", "G2": "G2 Script lock", "G3": "G3 Look and character lock",
    "G4": "G4 Paid call", "G5": "G5 Mac model install", "G6": "G6 Final cut",
    "G7": "G7 Publish", "G8": "G8 Likeness or voice clone", "G9": "G9 Music or licensed asset",
}
# gate -> the roles that prepare or feed it (production-team.md sections 2 and 5).
GATE_ROLES = {
    "G1": ("studio-showrunner",),
    "G2": ("studio-writer", "studio-researcher"),
    "G3": ("studio-art-director", "studio-character-designer"),
    "G4": ("studio-generation-operator",),
    "G5": ("studio-generation-operator", "studio-sound"),
    "G6": ("studio-editor", "studio-continuity-qa"),
    "G7": ("studio-channel-manager", "studio-packaging", "studio-rights-provenance"),
    "G8": ("studio-rights-provenance", "studio-character-designer", "studio-voice"),
    "G9": ("studio-sound", "studio-rights-provenance"),
}

EXPECTED_FOLDERS = [
    {"path": "Pipeline Studio", "default_agent": None},
    {"path": "Pipeline Studio/Conductor", "default_agent": CONDUCTOR},
    *({"path": f"Pipeline Studio/{name}", "default_agent": name} for name in STUDIO),
    {"path": "Pipeline Studio/Projects", "default_agent": DIRECTOR},
]

AGENT_KEYS = {"name", "description", "model", "includeMcpJson", "prompt", "resources", "tools",
              "allowedTools", "mcpServers", "toolsSettings"}
SKILL_URI = re.compile(r"skill://~/\.kiro/crew/skills/" + re.escape(APP_ID) + r"/([a-z0-9-]+)/SKILL\.md")

CHANNEL = re.compile(r"slack|telegram|discord|webex|teams|whatsapp|imessage|feishu|wecom|weixin|"
                     r"youtube|send_message|credential|secret|token|oauth|password", re.I)
LM_STUDIO_TOOL = re.compile(r"lm.?studio|\blms\b|load|unload|start_server", re.I)
LM_STUDIO_TEXT = ("lms load", "lms unload", "lms server start", "lms get", "/models/load",
                  "/models/unload", "/v1/models/load", "/api/v0/models/load")
SHELL_TOOLS = {"execute_bash", "shell", "code", "use_aws", "use_subagent"}
HTTP_SHELL_SPAWN = re.compile(r"http|curl|request|fetch|bash|shell|exec|spawn|subagent|\bcrew\b|"
                              r"session_fork|use_aws|code\b", re.I)
LM_RULE = "You never load, unload or start an LM Studio model, by any API, command or tool."
CREDENTIAL_RULE = "You never hold, request or handle channel credentials"
LOOPBACK_BLOCK = [r".*127\.0\.0\.1.*", r".*localhost.*", r".*\[::1\].*", r".*0\.0\.0\.0.*"]
DENIED_WRITES = ["~/.ssh/**", "~/.aws/**", "~/.kiro/**", "~/.config/**", "**/.env", "**/.env.*"]
CONDUCTOR_DENIED_WRITES = ["~/.ssh/**", "~/.aws/**", "~/.config/**", "**/.env", "**/.env.*",
                           "~/.kiro/agents/**", "~/.kiro/settings/**", "~/.kiro/steering/**"]
# Every MCP tool an agent holds, in app.json's permissions.mcpTools order (R33: it listed two).
MCP_TOOLS = ["@kirocrew-dashboard/chat_folder_tree", "@kirocrew-dashboard/chat_folder_create",
             "@kirocrew-dashboard/session_create", "@kirocrew-dashboard/session_send",
             "@kirocrew-work/work_brief", "@kirocrew-work/work_report",
             "@kirocrew-work/work_ledger_read", "@kirocrew-work/work_ledger_record"]


def agent(name):
    return json.loads((APP / "agents" / f"{name}.json").read_text(encoding="utf-8"))


def manifest():
    return json.loads((APP / "app.json").read_text(encoding="utf-8"))


def mapped_skills(spec):
    out = []
    for resource in spec.get("resources", []):
        match = SKILL_URI.fullmatch(resource)
        out.append(match.group(1) if match else resource)
    return out


class Roster(unittest.TestCase):
    def test_exactly_seventeen_studio_agents_plus_the_conductor(self):
        names = sorted(p.stem for p in (APP / "agents").glob("*.json"))
        self.assertEqual(len(STUDIO), 17)
        self.assertEqual(names, sorted(STUDIO + (CONDUCTOR,)))
        self.assertEqual(len(names), 18)

    def test_every_agent_file_is_valid_json_in_the_conductor_schema(self):
        for name in STUDIO + (CONDUCTOR,):
            with self.subTest(agent=name):
                raw = (APP / "agents" / f"{name}.json").read_bytes()
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), "BOM")
                self.assertNotIn(b"\r", raw)
                spec = json.loads(raw.decode("utf-8"))
                self.assertLessEqual(set(spec), AGENT_KEYS)
                for key in ("name", "description", "model", "prompt", "resources", "tools", "allowedTools"):
                    self.assertIn(key, spec)
                self.assertEqual(spec["name"], name)
                self.assertEqual(spec["model"], "auto")
                self.assertIs(spec["includeMcpJson"], False)
                self.assertEqual(spec.get("mcpServers", {}), {})
                self.assertTrue(spec["description"].strip())
                self.assertGreater(len(spec["prompt"]), 400)


class Tools(unittest.TestCase):
    def test_each_agent_holds_exactly_its_expected_tools(self):
        self.assertEqual(set(EXPECTED_TOOLS), set(STUDIO + (CONDUCTOR,)))
        for name, (tools, allowed) in EXPECTED_TOOLS.items():
            with self.subTest(agent=name):
                spec = agent(name)
                self.assertEqual(spec["tools"], tools)
                self.assertEqual(spec["allowedTools"], allowed)

    def test_auto_approved_tools_are_a_subset_and_never_write_or_reach_out(self):
        asks_first = {"fs_write", "execute_bash", "web_search", "web_fetch",
                      "@kirocrew-dashboard/session_create", "@kirocrew-dashboard/session_send",
                      "@kirocrew-dashboard/chat_folder_create"}
        for name in STUDIO:
            with self.subTest(agent=name):
                spec = agent(name)
                self.assertLessEqual(set(spec["allowedTools"]), set(spec["tools"]))
                self.assertEqual(set(spec["allowedTools"]) & asks_first, set())

    def test_writers_can_never_write_credential_or_agent_files(self):
        for name in STUDIO:
            spec = agent(name)
            with self.subTest(agent=name):
                if "fs_write" in spec["tools"]:
                    self.assertEqual(spec["toolsSettings"]["write"]["deniedPaths"], DENIED_WRITES)
                else:
                    self.assertNotIn("write", spec.get("toolsSettings", {}))

    def test_the_conductor_cannot_write_credential_or_agent_definition_files(self):
        # R33: its one write is the installed app's data/config.json, under ~/.kiro/crew/apps/, so it
        # cannot take the workers' ~/.kiro/** rule; it denies the credential paths and the folders that
        # define agents, settings and steering instead. Every write still asks first.
        settings = agent(CONDUCTOR)["toolsSettings"]
        self.assertEqual(settings, {"write": {"deniedPaths": CONDUCTOR_DENIED_WRITES}})
        self.assertEqual(set(DENIED_WRITES) - set(CONDUCTOR_DENIED_WRITES), {"~/.kiro/**"})
        self.assertNotIn("fs_write", agent(CONDUCTOR)["allowedTools"])

    def test_no_prompt_tells_an_agent_to_use_a_work_tool_it_does_not_hold(self):
        # R33: studio-director's rule 6 told it to "report work_report status=question", a worker tool
        # it never held (it is the one the workers report to).
        work_tool = re.compile(r"\b(work_brief|work_report|work_ledger_read|work_ledger_record)\b")
        for name in STUDIO + (CONDUCTOR,):
            spec = agent(name)
            held = {ref.split("/", 1)[1] for ref in spec["tools"] if ref.startswith("@kirocrew-work/")}
            with self.subTest(agent=name):
                self.assertLessEqual(set(work_tool.findall(spec["prompt"])), held)

    def test_no_agent_holds_a_shell_spawn_or_whole_server(self):
        for name in STUDIO:
            with self.subTest(agent=name):
                tools = agent(name)["tools"]
                self.assertEqual(SHELL_TOOLS & set(tools), set())
                for ref in tools:
                    self.assertFalse(ref.startswith("@kirocrew-core"), ref)
                    if ref.startswith("@"):
                        self.assertIn("/", ref, f"{ref}: grant per-tool refs, not a whole server")

    def test_no_studio_agent_can_reach_the_run_routes_by_http_shell_or_spawn(self):
        # Conductor ruling 2026-10-06 (Q1): runs start only when Luis presses Start in a run tab.
        # The only fetch tool is web_fetch: GET only, held by two research roles, loopback blocked,
        # so it cannot reach the gateway or /apps/pipeline-studio/api/studio/.
        for name in STUDIO:
            spec = agent(name)
            for ref in spec["tools"]:
                with self.subTest(agent=name, ref=ref):
                    self.assertIsNone(HTTP_SHELL_SPAWN.search(ref.replace("web_fetch", "")))
            if "web_fetch" in spec["tools"]:
                self.assertIn(name, ("studio-researcher", "studio-rights-provenance"))
                self.assertEqual(spec["toolsSettings"]["web_fetch"]["blocked"], LOOPBACK_BLOCK)
        director = set(agent(DIRECTOR)["tools"])
        self.assertEqual(director & {"web_fetch", "web_search"}, set())


class Credentials(unittest.TestCase):
    def test_no_agent_holds_a_channel_or_credential_tool(self):
        for name in STUDIO + (CONDUCTOR,):
            spec = agent(name)
            for ref in spec["tools"] + spec["allowedTools"]:
                with self.subTest(agent=name, ref=ref):
                    self.assertIsNone(CHANNEL.search(ref))
            self.assertEqual(spec.get("mcpServers", {}), {})
            self.assertIsNone(CHANNEL.search(json.dumps(spec.get("toolsSettings", {}))), name)

    def test_every_studio_prompt_refuses_channel_credentials(self):
        for name in STUDIO:
            with self.subTest(agent=name):
                self.assertIn(CREDENTIAL_RULE, agent(name)["prompt"])


class LmStudio(unittest.TestCase):
    def test_no_agent_can_load_or_unload_a_model(self):
        for name in STUDIO + (CONDUCTOR,):
            spec = agent(name)
            for ref in spec["tools"] + spec["allowedTools"]:
                with self.subTest(agent=name, ref=ref):
                    self.assertIsNone(LM_STUDIO_TOOL.search(ref))
            for text in LM_STUDIO_TEXT:
                self.assertNotIn(text, spec["prompt"].lower(), name)

    def test_every_studio_prompt_carries_the_rule(self):
        for name in STUDIO:
            with self.subTest(agent=name):
                self.assertIn(LM_RULE, agent(name)["prompt"])

    def test_web_fetch_cannot_reach_loopback(self):
        holders = [n for n in STUDIO if "web_fetch" in agent(n)["tools"]]
        self.assertEqual(holders, ["studio-researcher", "studio-rights-provenance"])
        for name in holders:
            with self.subTest(agent=name):
                self.assertEqual(agent(name)["toolsSettings"]["web_fetch"]["blocked"], LOOPBACK_BLOCK)

    def test_no_skill_names_a_load_command(self):
        for name, folder in SKILL_DIRS.items():
            if name in (RUN_PATH_SKILL, "session-folders"):
                continue  # owned elsewhere
            text = (folder / "SKILL.md").read_text(encoding="utf-8").lower()
            for needle in LM_STUDIO_TEXT:
                with self.subTest(skill=name, text=needle):
                    self.assertNotIn(needle, text)


class Skills(unittest.TestCase):
    def test_each_agent_maps_exactly_its_expected_skills(self):
        self.assertEqual(set(EXPECTED_SKILLS), set(STUDIO + (CONDUCTOR,)))
        for name, skills in EXPECTED_SKILLS.items():
            with self.subTest(agent=name):
                self.assertEqual(mapped_skills(agent(name)), skills)

    def test_the_app_ships_thirty_three_skills_and_the_team_ships_thirty_one(self):
        used = {s for skills in EXPECTED_SKILLS.values() for s in skills}
        self.assertEqual(len(TEAM_SKILLS), 31)
        self.assertEqual(len(set(TEAM_SKILLS)), 31)
        self.assertEqual(used, set(TEAM_SKILLS) | {RUN_PATH_SKILL, "session-folders"})
        self.assertEqual(len(used), 33)
        on_disk = sorted(p.parent.name for p in (APP / "skills").glob("*/SKILL.md"))
        self.assertEqual(on_disk, sorted(TEAM_SKILLS + (RUN_PATH_SKILL,)))

    def test_every_resource_resolves_inside_the_app(self):
        root = APP.resolve()
        for name in STUDIO + (CONDUCTOR,):
            for resource in agent(name)["resources"]:
                with self.subTest(agent=name, resource=resource):
                    match = SKILL_URI.fullmatch(resource)
                    self.assertIsNotNone(match, "only this app's skill:// URIs")
                    target = (SKILL_DIRS[match.group(1)] / "SKILL.md").resolve()
                    self.assertTrue(target.is_file())
                    self.assertTrue(target.is_relative_to(root))

    def test_every_team_skill_has_frontmatter_naming_its_folder(self):
        for name in TEAM_SKILLS:
            with self.subTest(skill=name):
                raw = (APP / "skills" / name / "SKILL.md").read_bytes()
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
                self.assertNotIn(b"\r", raw)
                text = raw.decode("utf-8")
                head = re.match(r"---\nname: ([a-z0-9-]+)\ndescription: (.+?)\n---\n", text, re.S)
                self.assertIsNotNone(head)
                self.assertEqual(head.group(1), name)
                self.assertGreater(len(text), 800)

    def test_no_team_skill_is_named_like_the_run_path_skill(self):
        self.assertNotIn(RUN_PATH_SKILL, TEAM_SKILLS)


class Gates(unittest.TestCase):
    def test_the_director_names_all_nine_gates(self):
        prompt = agent(DIRECTOR)["prompt"]
        self.assertEqual(len(GATES), 9)
        for label in GATES.values():
            with self.subTest(gate=label):
                self.assertIn(label, prompt)

    def test_each_gate_is_named_in_the_roles_that_prepare_it(self):
        self.assertEqual(set(GATE_ROLES), set(GATES))
        for gate, roles in GATE_ROLES.items():
            for role in roles:
                with self.subTest(gate=gate, role=role):
                    self.assertIn(GATES[gate], agent(role)["prompt"])

    def test_the_approval_gates_skill_defines_all_nine(self):
        text = (APP / "skills" / "approval-gates" / "SKILL.md").read_text(encoding="utf-8")
        for label in GATES.values():
            with self.subTest(gate=label):
                self.assertIn(label, text)
        self.assertEqual(len(re.findall(r"^\| G[1-9] ", text, re.M)), 9)


class RunPath(unittest.TestCase):
    def test_the_director_starts_runs_only_through_the_signed_studio_routes(self):
        prompt = agent(DIRECTOR)["prompt"]
        self.assertIn("/apps/pipeline-studio/api/studio/", prompt)
        self.assertIn("one approval per paid call", prompt)
        self.assertIn("never spawn", prompt)
        self.assertIn("never shell out", prompt)

    def test_the_conductor_stays_read_only_and_points_at_the_director(self):
        prompt = agent(CONDUCTOR)["prompt"]
        self.assertIn("studio-director", prompt)
        self.assertIn("run tabs", prompt)
        self.assertIn("Read-only towards the video-pipeline repository", prompt)

    def test_the_conductor_describes_the_bundled_engine_default(self):
        # R33: since 2.2.0 the backend falls back to the bundled engine; the prompt still said the
        # repository path was required and that a missing setting exits with code 2.
        prompt = agent(CONDUCTOR)["prompt"]
        self.assertNotIn("The repository path is required", prompt)
        self.assertIn("The repository path is optional", prompt)
        self.assertIn("it uses the video-pipeline engine bundled in the app's engine/ folder", prompt)
        self.assertIn("it never falls back to the bundle", prompt)
        self.assertIn("Run controls: Mac/Linux only", prompt)


class Folders(unittest.TestCase):
    def test_the_declaration_is_exactly_the_twenty_studio_folders(self):
        decl = json.loads((APP / "setup" / "session-folders.json").read_text(encoding="utf-8"))
        self.assertEqual(decl["schema"], 1)
        self.assertEqual(decl["app"], APP_ID)
        self.assertEqual(decl["folders"], EXPECTED_FOLDERS)
        self.assertEqual(len(decl["folders"]), 20)
        self.assertEqual(decl["folders"][:2], [{"path": "Pipeline Studio", "default_agent": None},
                                               {"path": "Pipeline Studio/Conductor",
                                                "default_agent": CONDUCTOR}])

    def test_the_vendored_planner_accepts_it(self):
        spec = importlib.util.spec_from_file_location(
            "ps_session_folders", APP / "setup" / "session-folders" / "session_folders.py")
        sf = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sf)
        decl, errors = sf.load(APP)
        self.assertEqual(errors, [])
        self.assertLessEqual(len(decl["folders"]), sf.MAX_FOLDERS)


class Manifest(unittest.TestCase):
    def test_app_json_lists_every_agent_and_skill(self):
        m = manifest()
        self.assertEqual(sorted(m["agents"]), sorted(f"agents/{n}.json" for n in STUDIO + (CONDUCTOR,)))
        self.assertEqual(sorted(m["skills"]),
                         sorted(["setup/session-folders", f"skills/{RUN_PATH_SKILL}"]
                                + [f"skills/{n}" for n in TEAM_SKILLS]))

    def test_mcp_tools_declares_every_mcp_tool_an_agent_holds(self):
        held = {ref for name in STUDIO + (CONDUCTOR,) for ref in agent(name)["tools"] if ref.startswith("@")}
        self.assertEqual(manifest()["permissions"]["mcpTools"], MCP_TOOLS)
        self.assertEqual(set(MCP_TOOLS), held)


if __name__ == "__main__":
    unittest.main()
