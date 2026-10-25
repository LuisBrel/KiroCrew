"""tools/host_setup.py registers every specialist as a routable crew and never overrides the host."""
import io
import importlib.util
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

APP = Path(__file__).resolve().parents[1]


def _tool():
    spec = importlib.util.spec_from_file_location("host_setup", APP / "tools" / "host_setup.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeCli:
    """Stands in for the kirocrew CLI: crews and their trigger values in a dict."""

    def __init__(self, crews):
        self.crews = {k: dict(v) for k, v in crews.items()}
        self.calls = []

    def __call__(self, args):
        self.calls.append(args)
        if args[:2] == ["config", "get"]:
            _, name, field = args[2].split(".")
            crew = self.crews.get(name)
            return (0, crew.get(field, "")) if crew else (1, "")
        if args[:2] == ["config", "set"]:
            _, name, field = args[2].split(".")
            self.crews[name][field] = args[3]
            return 0, ""
        if args[:2] == ["agent", "create"]:
            name = args[args.index("--name") + 1]
            self.crews[name] = {"kiro_agent": args[args.index("--kiro-agent") + 1], "triggers": ""}
            return 0, f"Created agent: {name}"
        return 2, "unexpected call"


class HostSetup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tool = _tool()
        cls.agents, cls.triggers = cls.tool.load(APP)
        cls.roster = json.loads((APP / "data" / "roster.v1.json").read_text(encoding="utf-8"))

    def test_every_specialist_has_routing_words(self):
        specialists = [a for a in self.agents if a != "software-engineering-lead-swe"]
        self.assertEqual(sorted(self.triggers), sorted(specialists))
        for name, words in self.triggers.items():
            with self.subTest(agent=name):
                self.assertTrue(all(w.strip() for w in words.split(",")), words)

    def test_fresh_host_gets_every_crew_and_its_words(self):
        cli = FakeCli({})
        self.assertEqual(self.tool.main([], run=cli, app=APP), 0)
        self.assertEqual(sorted(cli.crews), sorted(self.agents))
        for name, words in self.triggers.items():
            self.assertEqual(cli.crews[name]["triggers"], words)

    def test_second_run_changes_nothing(self):
        cli = FakeCli({})
        self.tool.main([], run=cli, app=APP)
        cli.calls.clear()
        self.assertEqual(self.tool.main([], run=cli, app=APP), 0)
        self.assertEqual([c for c in cli.calls if c[1] in ("set", "create")], [])

    def test_host_words_are_never_overwritten(self):
        crews = {a: {"kiro_agent": a, "triggers": ""} for a in self.agents}
        crews["ui-engineer-swe"]["triggers"] = "only-my-words"
        cli = FakeCli(crews)
        self.assertEqual(self.tool.main([], run=cli, app=APP), 0)
        self.assertEqual(cli.crews["ui-engineer-swe"]["triggers"], "only-my-words")

    def test_playbook_says_how_to_load_the_routing_tool(self):
        text = (APP / "skills" / "software-engineering-control" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn('tool_search(tool_id="kirocrew-core::route_crew")', text)
        self.assertIn("setup/routing.json", text)

    def test_check_writes_nothing(self):
        cli = FakeCli({})
        self.assertEqual(self.tool.main(["--check"], run=cli, app=APP), 1)
        self.assertEqual(cli.crews, {})

    def test_help_writes_nothing(self):
        cli = FakeCli({})
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(self.tool.main(["--help"], run=cli, app=APP), 0)
        self.assertIn("Usage:", output.getvalue())
        self.assertEqual(cli.calls, [])
        self.assertEqual(cli.crews, {})

    def test_unknown_argument_is_refused_before_touching_the_host(self):
        cli = FakeCli({})
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            self.assertEqual(self.tool.main(["--typo"], run=cli, app=APP), 2)
        self.assertIn("unknown host_setup argument", output.getvalue())
        self.assertEqual(cli.calls, [])
        self.assertEqual(cli.crews, {})


if __name__ == "__main__":
    unittest.main()
