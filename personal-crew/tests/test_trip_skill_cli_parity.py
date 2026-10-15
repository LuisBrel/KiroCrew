"""The router's CLI list and the CLI must agree, in both directions.

`SKILL.md` tells an agent which commands it has. A command renamed in `trip.py` would
leave the router pointing at something that no longer exists, and a command added
without a router line would be invisible. The list is parsed from both sides and
compared, the same way the conductor-coverage gate parses `configure.py`.
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
SKILL = APP / "skills" / "trip-planner" / "SKILL.md"
sys.path.insert(0, str(SCRIPTS))


def commands_the_router_names() -> set[str]:
    """Every backticked bare word in the router's 'offline surface' paragraph."""
    lines = SKILL.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if "offline surface is" in line)
    paragraph = []
    for line in lines[start:start + 6]:
        paragraph.append(line)
        if line.rstrip().endswith((".", "`records a finished stage; `clock`")) or "." in line.split("`")[-1]:
            break
    text = " ".join(paragraph)
    words = re.findall(r"`([a-z][a-z-]{1,20})`", text)
    # The paragraph also names the file and the engine; keep only plain command words.
    return {word for word in words if word not in {"trip", "py", "offline", "surface"}}


def commands_the_cli_has() -> set[str]:
    from trip import build_parser

    parser = build_parser()
    for action in parser._actions:  # argparse's subparser action carries the choices
        if getattr(action, "choices", None) and isinstance(action.choices, dict):
            return set(action.choices)
    raise AssertionError("trip.py has no subcommands — the parser changed shape")


class CliParityTests(unittest.TestCase):
    def test_the_router_names_every_command(self) -> None:
        named, actual = commands_the_router_names(), commands_the_cli_has()
        self.assertEqual(actual - named, set(),
                         "a command exists that the router does not name")

    def test_the_router_names_no_command_that_does_not_exist(self) -> None:
        named, actual = commands_the_router_names(), commands_the_cli_has()
        self.assertEqual(named - actual, set(),
                         "the router names a command the CLI does not have")

    def test_every_command_answers_for_itself(self) -> None:
        named = commands_the_router_names()
        self.assertIn("check", named)
        self.assertIn("compare", named)
        self.assertIn("pricecards", named)
        self.assertGreater(len(named), 12, "the parse found suspiciously few commands")


if __name__ == "__main__":
    unittest.main(verbosity=2)
