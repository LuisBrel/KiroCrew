"""Every `tools/linkedin/state.py` command the LinkedIn desk docs tell an agent to run must parse.

Each command is cut out of the markdown (backslash continuations joined, `# comments`
dropped, `<placeholders>` filled with a dummy value) and handed to state.py's own
argparse parser. Nothing is executed and no state is touched.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import re
import shlex
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EGO = ROOT / "vendor-skills" / "ego-browser"
DESK = EGO / "references" / "linkedin"
spec = importlib.util.spec_from_file_location("r13_state_py", EGO / "tools" / "linkedin" / "state.py")
STATE = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = STATE
spec.loader.exec_module(STATE)

CMD = re.compile(r"python3?\s+tools/linkedin/state\.py\b")
# A placeholder takes the value a real call would carry, chosen per flag where it matters.
FILL = {"--archetype": "2", "--class": "disagree_evidence", "--status": "pitched", "--stage": "t+24h",
        "--sweep-stage": "t+24h", "--severity": "number", "--remedy": "first_comment",
        "--action": "reply", "--since": "2026-07-01", "--hook-pattern": "arithmetic_result"}


def doc_commands():
    """Yield (relative path, line number, argv) for every state.py command line in the desk docs."""
    files = sorted(DESK.rglob("*.md")) + [EGO / "SKILL.md"]
    for path in files:
        lines = path.read_text(encoding="utf-8").splitlines()
        i = 0
        while i < len(lines):
            line = lines[i]
            for m in CMD.finditer(line):
                start = i
                tail = line[m.end():]
                # A command in inline code ends at the closing backtick; in a fence, at the line end.
                inline = line[:m.start()].count("`") % 2 == 1
                if inline:
                    tail = tail.split("`", 1)[0]
                else:
                    while tail.rstrip().endswith("\\") and i + 1 < len(lines):
                        i += 1
                        tail = tail.rstrip()[:-1] + " " + lines[i]
                tail = tail.split(" # ", 1)[0].split("\t#", 1)[0]
                tail = re.split(r"\s(?:&&|\|\||\||;)\s", tail)[0]
                yield path.relative_to(ROOT).as_posix(), start + 1, tail, inline
            i += 1


def name_only(argv: list[str], inline: bool) -> bool:
    """`state.py add-idea` named in prose is a reference, not a call: only the name is checked."""
    return inline and len(argv) == 1


def to_argv(tail: str) -> list[str]:
    tail = re.sub(r"\[([^\[\]]*)\]", r"\1", tail)          # optional groups are shown with []
    try:
        argv = shlex.split(tail.replace("\\$", "$"))
    except ValueError as exc:  # unbalanced quotes: report it as a broken command
        return ["<unparsable>", str(exc)]
    for n, tok in enumerate(argv):  # prose after an inline command ("... or ...")
        if tok in ("or", "and"):
            argv = argv[:n]
            break
    out = []
    for n, tok in enumerate(argv):
        if re.fullmatch(r"<[^>]*>|\.\.\.", tok) or re.fullmatch(r"\"?<[^>]*>\"?", tok):
            prev = out[-1] if out else ""
            out.append("1" if tok.strip('"<>').lower() in ("n", "number") else FILL.get(prev, "x"))
        else:
            out.append(re.sub(r"<[^>]*>", "x", tok))
    return out


def parse(argv: list[str]) -> str | None:
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            STATE.build_parser().parse_args(argv)
    except SystemExit as exc:
        return err.getvalue().strip().splitlines()[-1] if exc.code else None
    return None


class DeskCommandsParseTests(unittest.TestCase):
    def test_every_documented_state_command_parses(self) -> None:
        bad, seen = [], 0
        names = set(next(a for a in STATE.build_parser()._actions
                         if isinstance(a, argparse._SubParsersAction)).choices)
        for rel, line, tail, inline in doc_commands():
            argv = to_argv(tail)
            if not argv or argv[0] in ("--help", "-h") or "--help" in argv:
                continue
            seen += 1
            if name_only(argv, inline):
                problem = None if argv[0] in names else "no such subcommand: " + argv[0]
            else:
                problem = parse(argv)
            if problem:
                bad.append("%s:%d  state.py %s  ->  %s" % (rel, line, " ".join(argv), problem))
        self.assertGreater(seen, 20, "the scan found too few commands; the extractor is broken")
        self.assertEqual(bad, [], "\n" + "\n".join(bad))

    def test_desk_uses_only_real_sweep_stages_and_idea_statuses(self) -> None:
        stages = set(STATE.SWEEP_STAGES)
        statuses = set(STATE.IDEA_STATUSES)
        for rel, line, tail, _inline in doc_commands():
            argv = to_argv(tail)
            for flag, allowed in (("--sweep-stage", stages), ("--stage", stages), ("--status", statuses)):
                if flag in argv and argv[0] in ("add-engagement", "update-metrics", "set-status", "list"):
                    value = argv[argv.index(flag) + 1]
                    if argv[0] == "list" and "posts" in argv:
                        continue
                    with self.subTest(where="%s:%d" % (rel, line), flag=flag):
                        self.assertIn(value, allowed)

    def test_extractor_catches_a_wrong_command(self) -> None:
        # The guard itself: a subcommand and a flag that do not exist must both be refused.
        self.assertIsNotNone(parse(to_argv("list-ideas --status open")))
        self.assertIsNotNone(parse(to_argv("add-post --slug s --chars 10")))
        self.assertIsNone(parse(to_argv("list ideas --status pitched")))


if __name__ == "__main__":
    unittest.main()
