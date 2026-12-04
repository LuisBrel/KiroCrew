"""Lint the ego-browser site packs in references/sites/.

Usage:
  python3 tools/sites/lint_pack.py --all
  python3 tools/sites/lint_pack.py references/sites/gmail.md [...]

A pack is references/sites/<site>.md, where <site> is a key of tools/sites/tiers.json.
Each action is a `### <site>.<action> - <title>` heading under `## Actions`, followed by
`Tier:`, a ```js recipe, `Read-back:` (T1, T2) and `Approval:` (T2). The checks:

  P001 the pack's site is in the tier table         P009 `Bulk: yes` needs a count in Approval
  P002 required sections are present                P010 every call exists in references/api.md
  P003 action ids belong to this pack's site        P011 timeouts are 1000-30000 ms
  P004 exactly one Tier: T0, T1 or T2               P012 no pre-2.0 helper names
  P005 the tier matches the tier table              P013 the pack covers its table, once each
  P006 a ```js recipe                               P014 Research cites an https URL
  P007 T1 and T2 have a Read-back:                  P015 no home-directory path, no password typing
  P008 T2 has an Approval: and one // GATE line in its recipe
  P016 every pack has a row in references/sites/README.md (--all)
  P017 the index names only packs that exist (--all)
  P018 the index's rows are a real table: one row per pack, no duplicate site (--all)

references/sites/common.md (shared rules) and README.md (the index) are not packs: they
get P010-P012 and P015 only.
Offline: reads files, writes nothing. Exit 0 clean, 1 errors found, 2 bad arguments.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[2]
SITES_DIR = SKILL_DIR / "references" / "sites"
API_PATH = SKILL_DIR / "references" / "api.md"
TABLE_PATH = Path(__file__).resolve().with_name("tiers.json")
SHARED = ("common.md", "README.md")
REQUIRED_SECTIONS = ("## Actions", "## Stop and hand over", "## Pacing", "## Research")
LOCAL_HELPERS = {"reuseOrGoto"}
# `popup` and numbered pages name a second Page; check them as `page`.
CALL = re.compile(r"\b((?:page|p[1-9]\d*|task|popup|download|fileChooser)(?:\.(?:mouse|keyboard))?\.[A-Za-z]\w*)\s*\(")
ENTRY = re.compile(r"(?<![\w.])(taskSpace|listTaskSpaces|claimTaskSpace|takeOverTaskSpace|profiles)\s*\(")
HELPER = re.compile(r"(?<![\w.])([a-z]\w*)\(page\b")
RETIRED = re.compile(r"\b(openOrReuseTab|snapshotText|typeText|fillInput|captureScreenshot|waitForElement"
                     r"|useOrCreateTaskSpace|cliLog|gotoAndWait|completeTaskSpace|closeTaskSpace|ensureRealTab)\b"
                     r"|(?<![\w.])(js|cdp|wait)\(")
TIMEOUT = re.compile(r"timeout:\s*([\d_]+)")
PACING_WAIT = re.compile(r"\b(?:page|p[1-9]\d*|popup)\.waitForTimeout\(\s*([\d_]+)\s*\)")
ACTION = re.compile(r"^### ([a-z0-9-]+)\.([a-z0-9-]+)\b(.*)$")
FIELD = re.compile(r"^(Tier|Read-back|Approval|Bulk|Link):\s*(.*)$")
HOME_PATH = re.compile(r"/U[s]ers/|\\U[s]ers\\|/home/[a-z]")  # character class keeps this file clean for test_package
PASSWORD_INPUT = re.compile(r"(?i)(fill|type|insertText|paste)\s*\([^)]*pass(word|code)")


@dataclass
class Finding:
    pack: str
    line: int
    code: str
    message: str

    def __str__(self) -> str:
        return f"{self.pack}:{self.line}: {self.code} {self.message}"


def api_names(path: Path = API_PATH) -> set[str]:
    names = set()
    for cell in re.findall(r"^\| `([^`]+)`", path.read_text(encoding="utf-8"), re.M):
        match = re.match(r"([A-Za-z][\w.]*)", re.sub(r"^await\s+", "", cell))
        if match:
            names.add(match.group(1))
    return names


def js_blocks(lines: list[str]):
    """(first line number, block lines) for JavaScript fences, excluding JSON."""
    block, start, fenced = None, 0, False
    for n, line in enumerate(lines, 1):
        stripped = line.strip()
        if not fenced and stripped.startswith("```"):
            fenced = True
            if re.match(r"^```(?:js|javascript|mjs)(?:\s|$)", stripped, re.I):
                block, start = [], n + 1
        elif fenced and stripped.startswith("```"):
            if block is not None:
                yield start, block
            block, fenced = None, False
        elif block is not None:
            block.append(line)


def check_code(label: str, lines: list[str], names: set[str]) -> list[Finding]:
    out = []
    for start, block in js_blocks(lines):
        for offset, line in enumerate(block):
            n = start + offset
            for call in CALL.findall(line) + ENTRY.findall(line):
                checked = re.sub(r"^(?:popup|p[1-9]\d*)(?=\.)", "page", call)
                if checked not in names:
                    out.append(Finding(label, n, "P010", f"{call}() is not in references/api.md"))
            for helper in HELPER.findall(line):
                if helper not in LOCAL_HELPERS:
                    out.append(Finding(label, n, "P010", f"{helper}(page...) is not a run_ego.py helper"))
            if RETIRED.search(line):
                out.append(Finding(label, n, "P012", "pre-2.0 helper name"))
            for value in TIMEOUT.findall(line):
                ms = int(value.replace("_", ""))
                if not 1000 <= ms <= 30000:
                    out.append(Finding(label, n, "P011", f"timeout {value} ms is outside 1000-30000 ms"))
            for value in PACING_WAIT.findall(line):
                if int(value.replace("_", "")) > 30000:
                    out.append(Finding(label, n, "P011", f"wait {value} ms exceeds 30000 ms"))
            if PASSWORD_INPUT.search(line):
                out.append(Finding(label, n, "P015", "never type a password or code: hand off instead"))
    for n, line in enumerate(lines, 1):
        if HOME_PATH.search(line):
            out.append(Finding(label, n, "P015", "home-directory path: use a path relative to the task folder"))
    return out


def parse_actions(lines: list[str]):
    """{(site, action): {"line": n, "fields": {...}, "body": [...]}} in order of appearance, plus duplicates."""
    actions, dupes, current = {}, [], None
    in_actions = False
    for n, line in enumerate(lines, 1):
        if line.startswith("## "):
            in_actions = line.strip() == "## Actions"
            current = None
            continue
        if not in_actions:
            continue
        match = ACTION.match(line)
        if match:
            key = (match.group(1), match.group(2))
            if key in actions:
                dupes.append((n, key))
            current = actions.setdefault(key, {"line": n, "fields": {}, "body": [], "field_lines": {}})
            continue
        if current is None:
            continue
        current["body"].append(line)
        field = FIELD.match(line)
        if field:
            current["fields"].setdefault(field.group(1), []).append(field.group(2).strip())
            current["field_lines"].setdefault(field.group(1), n)
    return actions, dupes


def lint_pack(path: Path, table: dict, names: set[str]) -> list[Finding]:
    label = path.name
    lines = path.read_text(encoding="utf-8").splitlines()
    out = check_code(label, lines, names)
    if path.name in SHARED:
        return out
    site = path.stem
    expected = table["sites"].get(site)
    if expected is None:
        return out + [Finding(label, 1, "P001", f"site {site!r} is not in tools/sites/tiers.json")]
    text = "\n".join(lines)
    for section in REQUIRED_SECTIONS:
        if not re.search(rf"(?m)^{re.escape(section)}\s*$", text):
            out.append(Finding(label, 1, "P002", f"missing section {section!r}"))
    actions, dupes = parse_actions(lines)
    for n, key in dupes:
        out.append(Finding(label, n, "P013", f"action {key[0]}.{key[1]} appears twice"))
    for (asite, action), info in actions.items():
        n, fields = info["line"], info["fields"]
        aid = f"{asite}.{action}"
        if asite != site:
            out.append(Finding(label, n, "P003", f"{aid} does not belong to site {site!r}"))
            continue
        tiers = fields.get("Tier", [])
        if len(tiers) != 1 or tiers[0] not in ("T0", "T1", "T2"):
            out.append(Finding(label, n, "P004", f"{aid} needs exactly one 'Tier: T0|T1|T2'"))
            continue
        tier = tiers[0]
        if action in expected and expected[action] != tier:
            out.append(Finding(label, n, "P005", f"{aid} is {tier} here but {expected[action]} in tiers.json"))
        recipe = [b for _, b in js_blocks(info["body"])]
        if not recipe:
            out.append(Finding(label, n, "P006", f"{aid} has no ```js recipe"))
        if tier in ("T1", "T2") and not any(v for v in fields.get("Read-back", [])):
            out.append(Finding(label, n, "P007", f"{aid} is {tier} and needs a 'Read-back:' line"))
        gates = sum(1 for block in recipe for line in block if line.strip().startswith("// GATE"))
        if tier == "T2":
            if not any(v for v in fields.get("Approval", [])):
                out.append(Finding(label, n, "P008", f"{aid} is T2 and needs an 'Approval:' line"))
            if gates != 1:
                out.append(Finding(label, n, "P008", f"{aid} is T2: its recipe needs exactly one '// GATE' line, found {gates}"))
        elif gates:
            out.append(Finding(label, n, "P008", f"{aid} is {tier} but its recipe has a '// GATE' line: is it T2?"))
        if any(v.lower().startswith("yes") for v in fields.get("Bulk", [])):
            if not any("count" in v.lower() for v in fields.get("Approval", [])):
                out.append(Finding(label, n, "P009", f"{aid} is a bulk action: its Approval must confirm the count"))
    covered = {a for (s, a) in actions if s == site}
    for action in expected:
        if action not in covered:
            out.append(Finding(label, 1, "P013", f"{site}.{action} is in tiers.json but has no action here"))
    for action in sorted(covered - set(expected)):
        out.append(Finding(label, actions[(site, action)]["line"], "P013",
                           f"{site}.{action} is not in tiers.json"))
    research = re.split(r"(?m)^## ", text.split("## Research", 1)[1], maxsplit=1)[0] if "## Research" in text else ""
    if not re.search(r"https://\S+", research):
        out.append(Finding(label, 1, "P014", "Research cites no https URL"))
    return out


def lint(paths, table_path: Path = TABLE_PATH, api_path: Path = API_PATH) -> list[Finding]:
    table = json.loads(Path(table_path).read_text(encoding="utf-8"))
    names = api_names(api_path)
    out = []
    for path in paths:
        out.extend(lint_pack(Path(path), table, names))
    return out


def all_packs(sites_dir: Path = SITES_DIR) -> list[Path]:
    return sorted(sites_dir.glob("*.md"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Lint the ego-browser site packs.")
    parser.add_argument("packs", nargs="*", help="pack files (default with --all: every references/sites/*.md)")
    parser.add_argument("--all", action="store_true", help="lint every pack and check the table is fully covered")
    args = parser.parse_args(argv)
    if not args.packs and not args.all:
        parser.print_usage()
        return 2
    paths = [Path(p) for p in args.packs] or all_packs()
    missing = [str(p) for p in paths if not p.is_file()]
    if missing:
        print("lint_pack: no such file: " + ", ".join(missing))
        return 2
    findings = lint(paths)
    if args.all:
        table = json.loads(TABLE_PATH.read_text(encoding="utf-8"))
        present = {p.stem for p in paths}
        for site in table["sites"]:
            if site not in present:
                findings.append(Finding(f"{site}.md", 0, "P001", "site in tiers.json has no pack"))
        readme = SITES_DIR / "README.md"
        if readme.is_file():
            index = readme.read_text(encoding="utf-8")
            for pack in paths:
                if pack.name not in SHARED and f"`references/sites/{pack.name}`" not in index:
                    findings.append(Finding("README.md", 0, "P016", f"{pack.name} has no row in references/sites/README.md"))
            for name in sorted(set(re.findall(r"references/sites/([a-z0-9-]+[.]md)", index))):
                if not (SITES_DIR / name).is_file():
                    findings.append(Finding("README.md", 0, "P017", f"index names references/sites/{name}, which does not exist"))
            # A row that is not inside the table is not an index row: the four travel packs
            # (and a duplicate "Any other site") sat below the table, after the tools list,
            # where markdown renders them as pipe text inside a bullet — so the index did
            # not actually list them and P016's substring test passed anyway.
            rows = [line for line in index.splitlines() if line.startswith("| ")]
            lines = index.splitlines()
            # The table block: from the first line starting with `|` to the last one before
            # any other content. A row after that block is not a table row.
            table_lines = [i for i, line in enumerate(lines) if line.lstrip().startswith("|")]
            if table_lines:
                block_end = table_lines[0]
                for i in range(table_lines[0], len(lines)):
                    # A blank line ends a table in CommonMark's table extension, so the
                    # block is the run of consecutive table lines and nothing else.
                    if lines[i].lstrip().startswith("|"):
                        block_end = i
                    else:
                        break
                strays = [i for i in table_lines if i > block_end]
                if strays:
                    findings.append(Finding(
                        "README.md", 0, "P018",
                        f"{len(strays)} index row(s) sit below the table, where markdown does not render "
                        "them as rows"))
            seen: dict[str, int] = {}
            for row in rows:
                cells = [cell.strip() for cell in row.strip("|").split("|")]
                if len(cells) < 2 or set(cells[0]) <= set("- :"):
                    continue
                site, pack = cells[0], cells[1]
                if site in ("Site", ""):
                    continue
                if site in seen:
                    findings.append(Finding("README.md", 0, "P018",
                                            f"the index lists {site!r} twice"))
                seen[site] = seen.get(site, 0) + 1
                match = re.search(r"references/sites/([a-z0-9-]+[.]md)", pack)
                if match and not (SITES_DIR / match.group(1)).is_file():
                    findings.append(Finding("README.md", 0, "P018",
                                            f"the row for {site!r} points at a pack that does not exist"))
            for line in index.splitlines():
                if line.startswith("| ") and not line.rstrip().endswith("|"):
                    findings.append(Finding("README.md", 0, "P018",
                                            f"malformed index row: {line[:60]!r}"))
    for finding in findings:
        print(finding)
    actions = sum(len(v) for v in json.loads(TABLE_PATH.read_text(encoding="utf-8"))["sites"].values())
    print(f"lint_pack: {len(paths)} file(s), {actions} table actions, {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
