"""Python runtime-layout check (round 2, F6). Offline: fake kirocrew runner, temp home."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts import check_runtime_layout as layout

ROOT = Path(__file__).resolve().parents[1]


class LayoutTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        version = json.loads((ROOT / "app.json").read_text(encoding="utf-8"))["version"]
        self.info = {
            "enabled": True,
            "source": str(ROOT),
            "manifest": {"version": version, "agents": ["a", "b"], "skills": ["skills/aws-cli", "setup/session-folders"]},
        }

    def runner(self, command: list[str]) -> tuple[int, str]:
        if command[1:3] == ["agent", "list"]:
            return 0, "aws-agent  app\naws-operations-conductor  app\nkirocrew  builtin\n"
        if command[1:3] == ["app", "info"]:
            return 0, json.dumps(self.info)
        raise AssertionError(command)

    def test_missing_links_and_cli_are_reported_not_passed(self) -> None:
        failures = layout.check(self.home, runner=self.runner, kirocrew="")
        self.assertIn("kirocrew command is unavailable", failures)
        self.assertTrue(any(item.startswith("Codex AWS skill is not a link") for item in failures))

    def test_registration_and_shape_are_checked(self) -> None:
        failures = layout.check(self.home, runner=self.runner, kirocrew="kirocrew")
        self.assertFalse(any("register exactly one" in item for item in failures))
        self.assertFalse(any("must be enabled" in item for item in failures))
        self.info["enabled"] = False
        self.info["manifest"]["version"] = "0.0.1"
        failures = layout.check(self.home, runner=self.runner, kirocrew="kirocrew")
        self.assertTrue(any("must be enabled" in item for item in failures))
        self.assertTrue(any("is not this source's" in item for item in failures))

    def test_a_shared_skill_root_is_a_failure(self) -> None:
        (self.home / ".agents/skills/aws-cli").mkdir(parents=True)
        failures = layout.check(self.home, runner=self.runner, kirocrew="kirocrew")
        self.assertIn("shared AWS skill root would create duplicate discovery", failures)


if __name__ == "__main__":
    unittest.main()
