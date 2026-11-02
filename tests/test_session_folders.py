"""Session folders: every app declares its sidebar team, and the planner only ever adds.

Offline. The gateway is never called: the sidebar is a fake transport that can
only list and create, and it records every call so the tests can prove that
nothing was moved, renamed or deleted.
"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "docs" / "kirocrew-app-kit" / "session-folders"
SCHEMA_FILE = ROOT / "docs" / "schemas" / "session-folders.schema.json"
VENDORED = ("SKILL.md", "session_folders.py")
APPS = sorted(p.parent.name for p in ROOT.glob("*/app.json"))


def _load_module():
    spec = importlib.util.spec_from_file_location("session_folders", CANONICAL / "session_folders.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sf = _load_module()


class FakeSidebar:
    """A folder store reachable only through list and create, like the two granted tools."""

    def __init__(self, paths=(), create_limit=None):
        self.folders = []
        self.ops = []
        self.create_limit = create_limit
        for path in paths:
            parts = path.split("/")
            parent = self._id("/".join(parts[:-1])) if len(parts) > 1 else ""
            self.folders.append({"id": f"{len(self.folders):012x}", "name": parts[-1], "parent_id": parent})

    def _path(self, folder):
        names, cur = [], folder
        while cur:
            names.append(cur["name"])
            cur = next((f for f in self.folders if f["id"] == cur["parent_id"]), None)
        return "/".join(reversed(names))

    def _id(self, path):
        matches = [f["id"] for f in self.folders if self._path(f) == path]
        if len(matches) != 1:
            raise LookupError(f"{len(matches)} folders at {path!r}")
        return matches[0]

    def list_paths(self):
        self.ops.append(("list",))
        return [self._path(f) for f in self.folders]

    def create(self, name, parent):
        creates = sum(1 for op in self.ops if op[0] == "create")
        if self.create_limit is not None and creates >= self.create_limit:
            self.ops.append(("refused", name))
            raise sf.RateLimited("too many folders created recently")
        parent_id = self._id(parent) if parent else ""
        self.ops.append(("create", name, parent))
        self.folders.append({"id": f"{len(self.folders):012x}", "name": name, "parent_id": parent_id})


def team_decl(team="Team", agents=("alpha", "beta")):
    folders = [{"path": team, "default_agent": None},
               {"path": f"{team}/Conductor", "default_agent": "kirocrew-conductor"}]
    folders += [{"path": f"{team}/{a}", "default_agent": a} for a in agents]
    return {"schema": 1, "app": "demo", "folders": folders}


class Declarations(unittest.TestCase):
    def test_every_app_declares_a_valid_tree(self):
        self.assertTrue(APPS)
        for app in APPS:
            with self.subTest(app=app):
                path = ROOT / app / "setup" / "session-folders.json"
                self.assertTrue(path.is_file(), f"{app}: no setup/session-folders.json")
                manifest = json.loads((ROOT / app / "app.json").read_text(encoding="utf-8"))
                decl = json.loads(path.read_text(encoding="utf-8"))
                agents = sf.shipped_agents(ROOT / app, manifest)
                self.assertEqual(sf.validate(decl, manifest["name"], agents), [])

    def test_every_declared_path_matches_the_schema(self):
        schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
        path_rule = schema["properties"]["folders"]["items"]["properties"]["path"]
        good, bad = re.compile(path_rule["pattern"]), re.compile(path_rule["not"]["pattern"])
        self.assertEqual(schema["properties"]["folders"]["maxItems"], sf.MAX_FOLDERS)
        for app in APPS:
            path = ROOT / app / "setup" / "session-folders.json"
            if not path.is_file():
                continue  # reported by test_every_app_declares_a_valid_tree
            for entry in json.loads(path.read_text(encoding="utf-8"))["folders"]:
                with self.subTest(app=app, path=entry["path"]):
                    self.assertTrue(good.fullmatch(entry["path"]))
                    self.assertIsNone(bad.search(entry["path"]))


class VendoredCopies(unittest.TestCase):
    def test_every_app_ships_an_identical_copy(self):
        for app in APPS:
            for name in VENDORED:
                with self.subTest(app=app, file=name):
                    copy = ROOT / app / "setup" / "session-folders" / name
                    self.assertTrue(copy.is_file(), f"{app}: missing {name}")
                    self.assertEqual(copy.read_bytes(), (CANONICAL / name).read_bytes(),
                                     f"{app}/setup/session-folders/{name} drifted from the canonical copy")

    def test_every_app_registers_the_skill(self):
        # KiroCrew links only the skill directories app.json lists, so an
        # unregistered copy is invisible to the conductor that must run it.
        for app in APPS:
            with self.subTest(app=app):
                manifest = json.loads((ROOT / app / "app.json").read_text(encoding="utf-8"))
                self.assertIn("setup/session-folders", manifest.get("skills") or [],
                              f"{app}/app.json: add \"setup/session-folders\" to \"skills\"")

    def test_copies_are_lf_and_name_no_machine(self):
        for name in VENDORED:
            data = (CANONICAL / name).read_bytes()
            self.assertNotIn(b"\r", data)
            self.assertNotIn(b"Users\\", data)

    def test_planner_cannot_reach_the_network_or_kirocrew(self):
        source = (CANONICAL / "session_folders.py").read_text(encoding="utf-8")
        for banned in ("import socket", "urllib", "http.client", "import subprocess",
                       "requests", "kiro_crew", "os.system"):
            with self.subTest(banned=banned):
                self.assertNotIn(banned, source)


class Names(unittest.TestCase):
    BAD = ("", "a/b", "a\\b", ".", "..", "root", "ROOT", "0123456789ab", " lead", "trail ",
           "tab\there", "x" * 101)

    def test_bad_names_are_refused_by_validator_and_schema(self):
        schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
        rule = schema["properties"]["folders"]["items"]["properties"]["path"]
        good, bad = re.compile(rule["pattern"]), re.compile(rule["not"]["pattern"])
        for name in self.BAD:
            with self.subTest(name=name):
                self.assertIsNotNone(sf.name_error(name))
                if "/" not in name:
                    path = f"Team/{name}"
                    self.assertFalse(good.fullmatch(path) and not bad.search(path))

    def test_good_names_pass(self):
        for name in ("Personal", "Pipeline Studio", "Chief of Staff", "rs-writer", "x" * 100):
            with self.subTest(name=name):
                self.assertIsNone(sf.name_error(name))

    def test_traversal_paths_are_refused(self):
        for path in ("Team/../Other", "Team/./x", "/Team", "Team/", "Team//x", "../Team"):
            with self.subTest(path=path):
                decl = team_decl(agents=())
                decl["folders"].append({"path": path, "default_agent": None})
                self.assertTrue(sf.validate(decl, "demo", []))


class Validation(unittest.TestCase):
    def test_valid_team(self):
        self.assertEqual(sf.validate(team_decl(), "demo", ["alpha", "beta"]), [])

    def assertRefused(self, decl, agents=("alpha", "beta"), app="demo"):
        self.assertTrue(sf.validate(decl, app, list(agents)), json.dumps(decl)[:200])

    def test_refusals(self):
        decl = team_decl()
        decl["extra"] = 1
        self.assertRefused(decl)
        self.assertRefused({**team_decl(), "schema": 2})
        self.assertRefused({**team_decl(), "schema": True})
        self.assertRefused(team_decl(), app="other")
        self.assertRefused(team_decl(agents=("alpha",)))           # beta has no folder
        self.assertRefused(team_decl(agents=("alpha", "beta", "ghost")))  # ghost not shipped
        no_conductor = team_decl()
        del no_conductor["folders"][1]
        self.assertRefused(no_conductor)
        dup = team_decl()
        dup["folders"].append(dict(dup["folders"][2]))
        self.assertRefused(dup)
        late_parent = team_decl()
        late_parent["folders"].append({"path": "Team/x/y", "default_agent": None})
        late_parent["folders"].append({"path": "Team/x", "default_agent": None})
        self.assertRefused(late_parent)
        outside = team_decl()
        outside["folders"].append({"path": "Elsewhere", "default_agent": None})
        self.assertRefused(outside)
        nested_first = team_decl()
        nested_first["folders"].insert(0, {"path": "Team/early", "default_agent": None})
        self.assertRefused(nested_first)
        extra_key = team_decl()
        extra_key["folders"][0]["color"] = "red"
        self.assertRefused(extra_key)

    def test_folder_limit(self):
        agents = [f"agent-{i}" for i in range(39)]
        self.assertRefused(team_decl(agents=agents), agents=agents)  # 41 folders
        fits = [f"agent-{i}" for i in range(sf.FULL_COVERAGE_MAX_AGENTS)]
        self.assertEqual(sf.validate(team_decl(agents=fits), "demo", fits), [])

    def test_app_ships_its_own_conductor(self):
        decl = team_decl()
        decl["folders"][1]["default_agent"] = "demo-conductor"
        # The app's conductor lives in Conductor, so it needs no folder of its own.
        self.assertEqual(sf.validate(decl, "demo", ["alpha", "beta", "demo-conductor"]), [])
        self.assertRefused(decl)  # demo-conductor declared but not shipped
        other = team_decl()
        other["folders"][1]["default_agent"] = "alpha"
        self.assertRefused(other)  # Conductor must be the app's conductor or the core one

    def test_app_conductor_does_not_count_toward_coverage(self):
        agents = [f"agent-{i}" for i in range(sf.FULL_COVERAGE_MAX_AGENTS)]
        decl = team_decl(agents=agents)
        decl["folders"][1]["default_agent"] = "demo-conductor"
        self.assertEqual(len(decl["folders"]), sf.MAX_FOLDERS)
        self.assertEqual(sf.validate(decl, "demo", agents + ["demo-conductor"]), [])

    def test_a_grouped_folder_can_assign_an_agent_without_a_duplicate(self):
        agents = ["alpha", "beta"]
        decl = {
            "schema": sf.SCHEMA,
            "app": "demo",
            "folders": [
                {"path": "Team", "default_agent": None},
                {"path": "Team/Conductor", "default_agent": "demo-conductor"},
                {"path": "Team/Courses", "default_agent": None},
                {"path": "Team/Courses/Alpha Course", "default_agent": "alpha"},
                {"path": "Team/Courses/Beta Course", "default_agent": "beta"},
            ],
        }
        self.assertEqual(sf.validate(decl, "demo", agents + ["demo-conductor"]), [])

    def test_listed_exception_is_the_apps_own_conductor(self):
        # SE-W1: software-engineering-control kept its existing conductor's name.
        app, lead = "software-engineering-control", "software-engineering-lead-swe"
        decl = team_decl(agents=("x",))
        decl["app"] = app
        decl["folders"][1]["default_agent"] = lead
        self.assertEqual(sf.validate(decl, app, ["x", lead]), [])  # and it needs no folder of its own
        decl["folders"][1]["default_agent"] = f"{app}-conductor"
        self.assertRefused(decl, agents=("x", f"{app}-conductor"), app=app)  # the exception replaces the default
        other = team_decl()
        other["folders"][1]["default_agent"] = lead
        self.assertRefused(other, agents=("alpha", "beta", lead))  # an exception belongs to one app

    def test_large_app_may_group(self):
        agents = [f"agent-{i}" for i in range(sf.FULL_COVERAGE_MAX_AGENTS + 1)]
        decl = team_decl(agents=())
        decl["folders"].append({"path": "Team/Engineering", "default_agent": "agent-0"})
        self.assertEqual(sf.validate(decl, "demo", agents), [])


class Planning(unittest.TestCase):
    def run_until_complete(self, decl, sidebar, budget=sf.DEFAULT_BUDGET):
        runs = 0
        while True:
            runs += 1
            result = sf.apply(decl, sidebar.list_paths, sidebar.create, budget)
            if result["status"] != "pending" or runs > 20:
                return result, runs

    def test_creates_every_missing_folder_parents_first(self):
        decl = team_decl()
        sidebar = FakeSidebar()
        result, _ = self.run_until_complete(decl, sidebar)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(sidebar.list_paths(), [e["path"] for e in decl["folders"]])

    def test_idempotent(self):
        decl = team_decl()
        sidebar = FakeSidebar()
        self.run_until_complete(decl, sidebar)
        before = [dict(f) for f in sidebar.folders]
        again = sf.apply(decl, sidebar.list_paths, sidebar.create)
        self.assertEqual((again["status"], again["created"]), ("complete", []))
        self.assertEqual(sidebar.folders, before)

    def test_existing_folders_are_untouched_and_only_creates_happen(self):
        person = ["Personal", "Personal/Agents consolidation", "Work", "Team"]
        sidebar = FakeSidebar(person)
        before = [dict(f) for f in sidebar.folders]
        self.run_until_complete(team_decl(), sidebar)
        self.assertEqual(sidebar.folders[: len(before)], before)
        self.assertEqual({op[0] for op in sidebar.ops}, {"list", "create"})
        created = [op[1] for op in sidebar.ops if op[0] == "create"]
        self.assertEqual(created, ["Conductor", "alpha", "beta"])  # "Team" already existed

    def test_nests_into_an_existing_team_folder(self):
        sidebar = FakeSidebar(["Personal", "Personal/Agents consolidation"])
        decl = team_decl(team="Personal", agents=("personal-assistant",))
        self.run_until_complete(decl, sidebar)
        self.assertIn("Personal/Conductor", sidebar.list_paths())
        self.assertIn("Personal/Agents consolidation", sidebar.list_paths())

    def test_budget_spreads_a_large_tree_over_runs(self):
        agents = [f"agent-{i}" for i in range(29)]
        _, runs = self.run_until_complete(team_decl(agents=agents), FakeSidebar())
        self.assertEqual(runs, 4)  # 31 folders at 10 per run

    def test_rate_limit_stops_cleanly_and_resume_finishes(self):
        decl = team_decl(agents=[f"agent-{i}" for i in range(6)])
        sidebar = FakeSidebar(create_limit=3)
        first = sf.apply(decl, sidebar.list_paths, sidebar.create)
        self.assertEqual((first["status"], len(first["created"]), first["remaining"]), ("pending", 3, 5))
        sidebar.create_limit = None  # the 5-minute window passed
        result, _ = self.run_until_complete(decl, sidebar)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(len(sidebar.folders), 8)

    def test_ambiguous_existing_path_is_refused_without_creating(self):
        sidebar = FakeSidebar(["Team"])
        sidebar.folders.append({"id": "f" * 12, "name": "Team", "parent_id": ""})
        result = sf.apply(team_decl(), sidebar.list_paths, sidebar.create)
        self.assertEqual(result["status"], "refused")
        self.assertNotIn("create", {op[0] for op in sidebar.ops})

    def test_store_cap_is_refused_without_creating(self):
        existing = [f"Other {i}" for i in range(sf.STORE_CAP - 1)]
        result = sf.plan(team_decl(), existing)
        self.assertEqual((result["status"], result["calls"]), ("refused", []))

    def test_budget_bounds(self):
        for budget in (0, sf.DEFAULT_BUDGET + 1):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                sf.plan(team_decl(), [], budget)

    def test_plan_reports_default_agents(self):
        result = sf.plan(team_decl(), [])
        self.assertIn({"path": "Team/alpha", "default_agent": "alpha"}, result["default_agents"])
        self.assertEqual(result["calls"][0], {"name": "Team", "parent": None, "path": "Team"})


TREE = """\U0001f5c2\ufe0f Sidebar folder tree \u2014 3 folders, 1 live session (folder order: custom):
a1b2c3d4e5f6  Personal
  · dashboard:chat-1  Morning brief  [running]
  0a0b0c0d0e0f  Personal/Agents consolidation  (agent=kirocrew-conductor \u00b7 hidden)
abcdefabcdef  Work (old)  (project=~/work)
(unfiled \u2014 top level)
  · dashboard:chat-2  Untitled
"""


class ExistingInput(unittest.TestCase):
    def test_parses_saved_tree_output(self):
        self.assertEqual(sf.parse_existing(TREE),
                         ["Personal", "Personal/Agents consolidation", "Work (old)"])

    def test_parses_json_list(self):
        self.assertEqual(sf.parse_existing('["A", "A/B"]'), ["A", "A/B"])
        with self.assertRaises(ValueError):
            sf.parse_existing('[1]')


class CommandLine(unittest.TestCase):
    APP = "learning-hub"

    def run_cli(self, *args, stdin=None):
        script = ROOT / self.APP / "setup" / "session-folders" / "session_folders.py"
        done = subprocess.run([sys.executable, str(script), *args], capture_output=True,
                              input=stdin, timeout=60)
        return done.returncode, done.stdout.decode("utf-8")

    def test_check_and_wrong_app(self):
        self.assertEqual(self.run_cli("check", "--app", self.APP)[0], 0)
        self.assertEqual(self.run_cli("check", "--app", "venture-control")[0], 2)

    def test_plan_from_saved_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "tree.txt"
            tree.write_text(TREE, encoding="utf-8")
            code, out = self.run_cli("plan", "--app", self.APP, "--existing", str(tree))
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertEqual((result["status"], result["app"], len(result["calls"])),
                         ("pending", self.APP, 10))
        self.assertEqual(result["calls"][0]["parent"], None)

    def test_plan_from_stdin_matches_the_saved_file(self):
        # SEC-20: a conductor with no file-write tool pipes the tree in as `--existing -`.
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "tree.txt"
            tree.write_text(TREE, encoding="utf-8")
            from_file = self.run_cli("plan", "--app", self.APP, "--existing", str(tree))
        self.assertEqual(from_file[0], 0)
        for raw in (TREE.encode("utf-8"), b"\xef\xbb\xbf" + TREE.encode("utf-8")):  # UTF-8, and with a BOM
            with self.subTest(bom=raw.startswith(b"\xef")):
                self.assertEqual(self.run_cli("plan", "--app", self.APP, "--existing", "-", stdin=raw), from_file)
        code, out = self.run_cli("plan", "--app", self.APP, "--existing", "-",
                                 stdin=json.dumps(["Personal"]).encode("utf-8"))
        self.assertEqual((code, json.loads(out)["status"]), (0, "pending"))
        code, out = self.run_cli("plan", "--app", self.APP, "--existing", "-", stdin=b"\xff\xfe")
        self.assertEqual((code, json.loads(out)["status"]), (2, "refused"))  # not UTF-8: refused, no traceback


if __name__ == "__main__":
    unittest.main()
