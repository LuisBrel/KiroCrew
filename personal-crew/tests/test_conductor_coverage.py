"""The personal-crew-conductor knows the whole app: every configure.py action and its
arguments, every read view and flag, the setup steps, and the posting guard.

The action list is parsed from backend/configure.py itself (REQUIRED and the
allowed-field sets in _ops), so a new action that the prompt or the conductor's
skill does not name fails here. A second test runs every action through the real
CLI, preview then apply, on a throwaway copy of the app, as the conductor would.
Offline; nothing is installed.
"""
from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
if str(APP) not in sys.path:      # the runner's cwd is the app; pytest's is the repo root
    sys.path.insert(0, str(APP))
CONFIGURE = APP / "backend" / "configure.py"
AGENT = json.loads((APP / "agents" / "personal-crew-conductor.json").read_text(encoding="utf-8"))
SKILL_DIR = APP / "skills" / "personal-crew"
SKILL = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8") if (SKILL_DIR / "SKILL.md").is_file() else ""
PROMPT = AGENT["prompt"]
GUARD = ("Posting safety is read-only", "You never post", "Turning it on stays a terminal step Luis does himself")


def configure_contract() -> dict:
    """{'ops': {op: (allowed fields, required fields)}, 'show': [...], 'flags': [...]} from configure.py's own AST."""
    tree = ast.parse(CONFIGURE.read_text(encoding="utf-8"))
    required, allowed, show, flags = {}, {}, [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name == "REQUIRED":
                required = ast.literal_eval(node.value)
            elif name == "SHOW":
                show = list(ast.literal_eval(node.value))
        if isinstance(node, ast.FunctionDef) and node.name == "_ops":
            ret = next(n for n in ast.walk(node) if isinstance(n, ast.Return))
            for k, v in zip(ret.value.keys, ret.value.values):
                allowed[ast.literal_eval(k)] = set(ast.literal_eval(v.elts[0]))
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument":
            flags |= {a.value for a in node.args if isinstance(a, ast.Constant) and str(a.value).startswith("--")}
    return {"ops": {op: (allowed[op], set(required[op])) for op in required}, "show": show, "flags": sorted(flags),
            "allowed_keys": set(allowed)}


def param_ids() -> list[str]:
    src = (APP / "backend" / "params.py").read_text(encoding="utf-8")
    body = src.split("def _plan(", 1)[1].split("\n    def ", 1)[0]
    return sorted(set(re.findall(r'"((?:briefing|linkedin)\.[a-z]+)"', body)))


class ContractParse(unittest.TestCase):
    def test_the_parse_is_not_vacuous(self):
        c = configure_contract()
        self.assertEqual(len(c["ops"]), 10, c["ops"])
        self.assertEqual(c["allowed_keys"], set(c["ops"]), "REQUIRED and _ops name the same actions")
        for op, (allowed, req) in c["ops"].items():
            self.assertTrue(req <= allowed, op)
        self.assertEqual(len(c["show"]), 9)
        self.assertEqual(c["flags"], ["--approved", "--args", "--args-file", "--expect-sha", "--path"])
        self.assertEqual(param_ids(), ["briefing.ranking", "briefing.topics", "briefing.youtube", "linkedin.voice"])


class ConductorKnowsEveryAction(unittest.TestCase):
    def test_the_conductor_has_its_own_skill(self):
        manifest = json.loads((APP / "app.json").read_text(encoding="utf-8"))
        self.assertIn("skills/personal-crew", manifest["skills"])
        self.assertIn("personal-crew", AGENT["skills"])
        self.assertIn("skill://~/.kiro/crew/skills/personal-crew/personal-crew/SKILL.md", AGENT["resources"])
        self.assertTrue(SKILL.startswith("---\nname: personal-crew\n"), SKILL[:80])

    def test_prompt_names_every_action_with_its_arguments(self):
        for op, (allowed, _req) in configure_contract()["ops"].items():
            with self.subTest(op=op):
                m = re.search(re.escape(op) + r" \{([^}]*)\}", PROMPT)
                self.assertIsNotNone(m, f"the prompt does not name {op} {{fields}}")
                named = set(re.findall(r"[a-z_]+", m.group(1)))
                self.assertEqual(named, allowed, op)

    def test_skill_names_every_action_with_its_arguments(self):
        for op, (allowed, req) in configure_contract()["ops"].items():
            with self.subTest(op=op):
                row = next((l for l in SKILL.splitlines() if l.startswith(f"| `{op}` |")), None)
                self.assertIsNotNone(row, f"the skill has no table row for {op}")
                cell = row.split("|")[2]
                for field in allowed:
                    self.assertRegex(cell, r"`" + field + r"`", (op, field))
                for field in req:
                    self.assertIn(f"**`{field}`**", cell, f"{op}: {field} is required")

    def test_every_view_flag_and_parameter_id_is_named(self):
        c = configure_contract()
        for where, text in (("prompt", PROMPT), ("skill", SKILL)):
            for word in c["show"] + c["flags"] + param_ids() + ["preview", "apply", "show skills --path"]:
                with self.subTest(where=where, word=word):
                    self.assertIn(word, text)
        from backend.params import RANK_FIELDS, YT_FIELDS
        for f in YT_FIELDS + RANK_FIELDS:
            self.assertIn(f["key"], SKILL, f["key"])

    def test_setup_is_covered_and_every_doc_it_points_to_exists(self):
        self.assertIn("## Setup", SKILL)
        for word in ("session-folders", "chat_folder_tree", "chat_folder_create", "show overview", "Keychain",
                     "gateway", "voice_brief.py", "manual-only", "Ego Lite", "from_template"):
            self.assertIn(word, SKILL, word)
        for rel in re.findall(r"`((?:skills|vendor-skills|setup)/[^`\s]+\.md)`", SKILL):
            self.assertTrue((APP / rel).is_file(), rel)
        self.assertIn("personal-crew", PROMPT)
        self.assertIn("setup", PROMPT.lower())

    def test_discover_goes_to_the_agent_that_can_search(self):
        for text in (PROMPT, SKILL):
            self.assertIn("find good sources on", text)
            self.assertIn("personal-assistant", text)
        self.assertFalse({"web_search", "web_fetch"} & set(AGENT["tools"]), "the conductor never goes online")

    def test_single_conductor_delegates_without_making_the_user_route(self):
        text = " ".join(PROMPT.split())
        for phrase in (
            "single front door",
            "Do not tell Luis to open personal-assistant",
            "spawn_run",
            "session_ledger_read",
            "broad read-only research",
            "three to six probing questions",
            "full HTML/evidence edition",
            "do not manufacture extra user chats",
            "leave no ambiguous active background run",
            "spawn_release",
            "at most eight workers",
            "max_turns to 10",
            "16 child runs",
        ):
            self.assertIn(phrase, text)
        self.assertIn("@kirocrew-core/spawn_run", AGENT["tools"])
        self.assertNotIn("@kirocrew-core/spawn_sub_agents", AGENT["tools"])
        self.assertIn("KIROCREW_RUNTIME_PYTHON", text)
        manifest = json.loads((APP / "app.json").read_text(encoding="utf-8"))
        self.assertTrue(any("KIROCREW_RUNTIME_PYTHON" in item for item in manifest["configuration"]))
        for ref in (
            "@kirocrew-core/spawn_run",
            "@kirocrew-core/spawn_list",
            "@kirocrew-core/spawn_status",
            "@kirocrew-core/spawn_release",
            "@kirocrew-core/session_ledger_read",
            "@kirocrew-core/session_ledger_record",
        ):
            self.assertIn(ref, manifest["permissions"]["mcpTools"])
        self.assertIn("@kirocrew-core/session_ledger_record", AGENT["allowedTools"])
        self.assertIn("session-hygiene", AGENT["skills"])
        self.assertIn("@kirocrew-dashboard/chat_folder_move_session", AGENT["tools"])
        for field in ("tools", "allowedTools"):
            self.assertNotIn("@kirocrew-dashboard/chat_folder_file_self", AGENT[field])
        self.assertNotIn("@kirocrew-dashboard/chat_folder_move_session", AGENT["allowedTools"])
        self.assertIn("Use the exact dashboard:<slot> key", PROMPT)
        self.assertIn("@kirocrew-dashboard/session_close", AGENT["tools"])
        self.assertNotIn("@kirocrew-dashboard/session_close", AGENT["allowedTools"])
        self.assertNotIn(
            "@kirocrew-core/spawn_run",
            AGENT["allowedTools"],
            "a research wave needs one explicit owner approval",
        )
        skill = " ".join(SKILL.split())
        for phrase in (
            "Single front door",
            "Broad research comes before detailed probing",
            "references/orchestration.md",
            "person should not have to open",
        ):
            self.assertIn(phrase, skill)


class PostingStaysReadOnly(unittest.TestCase):
    def test_the_posting_guard_text_is_present_in_prompt_and_skill(self):
        for where, text in (("prompt", PROMPT), ("skill", SKILL)):
            for must in GUARD:
                with self.subTest(where=where, must=must):
                    self.assertIn(must, text)

    def test_no_tool_or_action_can_post(self):
        self.assertNotIn("fs_write", AGENT["tools"])
        self.assertNotIn("execute_bash", AGENT["allowedTools"])
        for op in configure_contract()["ops"]:
            self.assertFalse(re.search(r"linkedin|post|autopost|ego", op, re.I), op)
        self.assertNotIn("ego-browser", AGENT["skills"])
        self.assertNotRegex(PROMPT + SKILL, r"autopost\.py on\b(?![^.]*Luis)")



class EveryActionRunsAsTheConductorWouldRunIt(unittest.TestCase):
    """preview, then apply with the preview's base_sha and a recorded yes, for all ten actions."""

    def setUp(self):
        sys.path.insert(0, str(APP / "tests" / "browser"))
        import pc_harness  # noqa: PLC0415
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pc_harness.build_app(Path(self._tmp.name))
        shutil.copytree(APP / "backend", self.root / "backend", ignore=shutil.ignore_patterns("__pycache__"))

    def tearDown(self):
        self._tmp.cleanup()
        sys.path.remove(str(APP / "tests" / "browser"))

    def cli(self, *argv):
        from backend import configure  # noqa: PLC0415
        return configure.run(list(argv), root=self.root)

    def both(self, op, args):
        a = json.dumps(args)
        code, pre = self.cli("preview", op, "--args", a)
        self.assertEqual(code, 0, (op, pre))
        self.assertFalse(pre.get("errors"), (op, pre))
        self.assertTrue(pre.get("diff"), (op, "a preview shows a diff"))
        code, out = self.cli("apply", op, "--args", a, "--expect-sha", pre["base_sha"] or "none", "--approved", "yes, do that (Luis)")
        self.assertEqual((code, out.get("applied")), (0, True), (op, out))
        self.assertNotEqual(out["new_sha"], pre["base_sha"], op)
        return out

    def test_all_ten_actions_preview_then_apply(self):
        import yaml  # noqa: PLC0415
        from backend.sources import Sources  # noqa: PLC0415
        reg = yaml.safe_load((self.root / "skills/briefing/config/source-registry.yaml").read_text(encoding="utf-8"))
        src = next(s for s in reg["sources"] if s.get("status") == "enabled" and s.get("category") != "youtube"
                   and Sources.locked(s) is None)
        done = set()
        for op, args in (("channel.add", {"input": "@g6demo", "name": "G6 Demo"}),
                         ("channel.enable", {"key": "@g6demo", "enabled": False}),
                         ("channel.remove", {"key": "@g6demo"}),
                         ("source.toggle", {"id": src["id"], "on": False}),
                         ("source.add", {"url": "https://g6.example.org/feed.xml", "name": "G6 Feed",
                                         "category": src["category"], "kind": "rss"})):
            self.both(op, args)
            done.add(op)
        added = self.cli("show", "sources")[1]
        sid = next(r["id"] for r in added["added"] if r["url"] == "https://g6.example.org/feed.xml")
        self.both("source.enable", {"id": sid, "on": False}); done.add("source.enable")
        self.both("source.remove", {"id": sid}); done.add("source.remove")
        self.both("discover.accept", {"file": "robot-learning.json", "url": "https://robots.example.org/feed.xml",
                                      "category": src["category"]}); done.add("discover.accept")
        groups = {g["id"]: g for g in self.cli("show", "params")[1]["groups"]}
        rank = dict(groups["briefing.ranking"]["value"])
        rank["top_n"] = rank["top_n"] - 1 if rank["top_n"] > 1 else rank["top_n"] + 1
        topics = groups["briefing.topics"]["value"]
        for pid, value in (("briefing.ranking", rank),
                           ("briefing.youtube", {**groups["briefing.youtube"]["value"],
                                                 "enabled": not groups["briefing.youtube"]["value"]["enabled"]}),
                           ("briefing.topics", {**topics, "muted_terms": topics["muted_terms"] + ["g6-muted"]}),
                           ("linkedin.voice", {"from_template": True})):
            with self.subTest(param=pid):
                self.both("param.save", {"id": pid, "value": value})
        done.add("param.save")
        rel = "skills/date-planner/references/budget.md"
        self.both("skill.save", {"path": rel, "content": (self.root / rel).read_text(encoding="utf-8") + "\nG6 line.\n"})
        done.add("skill.save")
        self.assertEqual(done, set(configure_contract()["ops"]), "every action ran")
        for what in configure_contract()["show"]:
            with self.subTest(show=what):
                self.assertEqual(self.cli("show", what)[0], 0)

    def test_the_real_cli_runs_from_the_app_folder(self):
        p = subprocess.run([sys.executable, "-B", "backend/configure.py", "show", "safety"], cwd=self.root,
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("files", json.loads(p.stdout))

    def test_the_conductor_cannot_rewrite_its_own_rulebook(self):
        rel = "skills/personal-crew/SKILL.md"
        self.assertTrue((self.root / rel).is_file())
        text = (self.root / rel).read_text(encoding="utf-8").replace("You never post", "You may post")
        code, out = self.cli("preview", "skill.save", "--args", json.dumps({"path": rel, "content": text}))
        self.assertEqual((code, out.get("code")), (1, "read_only"), out)
        from backend.panel import Panel  # noqa: PLC0415
        row = next(s for s in Panel(self.root).skills.list()["skills"] if s["key"] == "skills/personal-crew")
        self.assertFalse(any(f["editable"] for f in row["files"]), row)


if __name__ == "__main__":
    unittest.main(verbosity=2)
