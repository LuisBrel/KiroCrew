"""Scaffold a new ego-browser site pack: pack file, tier entry, index row, lint.

Usage:
  python3 tools/sites/new_pack.py --site acme --name "Acme Shop" --url https://www.acme.example
  python3 tools/sites/new_pack.py --site acme --name "Acme Shop" --url https://www.acme.example --dry-run

Writes references/sites/<site>.md with the required sections and one starter T0
action (<site>.<action>, default `open`), adds the site to tools/sites/tiers.json
and a row to references/sites/README.md, then runs tools/sites/lint_pack.py --all.
The pack is a skeleton: replace the starter action with the site's real actions as
you verify them, and keep the lint at 0 findings. Writes nothing with --dry-run.

Exit: 0 clean, 1 written but lint found something, 2 bad arguments or a collision.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.parse
from datetime import date
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[2]
SITES_DIR = SKILL_DIR / "references" / "sites"
TABLE_PATH = Path(__file__).resolve().with_name("tiers.json")
README_PATH = SITES_DIR / "README.md"
LINT_PATH = Path(__file__).resolve().with_name("lint_pack.py")
KEY = re.compile(r"[a-z0-9][a-z0-9-]{0,40}")
TABLE_ANCHOR = '  "generic-site": {'
README_ANCHOR = "| Any other site |"
NL = chr(10)

PACK = '''# @NAME@ site pack

Browser recipes for **@NAME@** at `@HOST@`. Read `references/sites/common.md`
first. The starter action below is a skeleton: replace it with the site's real
actions as you verify them (the capture procedure is `common.md` section 9), and
keep `python3 tools/sites/lint_pack.py --all` at 0 findings.

## Before you start

- Build every link with `python3 tools/sites/urls.py <builder> ...` once this pack
  has a builder; until then open the starter URL and read the snapshot.
- Note here what the site needs before a recipe works: login walls, dialogs that
  swallow clicks, URL state that is not real state, list pagination.

## Actions

### @SITE@.@ACTION@ - Open @NAME@ and read the landing view
Tier: T0
Link: `@URL@` (obs)
Recipe:
```js
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");   // reuse the space across rounds
await reuseOrGoto(page, "@URL@", { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(3_000);                          // give the site's own script time to render
const view = await page.evaluate(`(() => ({ title: document.title, url: location.href }))()`);
console.log({ view });
```
Notes: replace this starter action with the site's real actions: one
`### @SITE@.<action>` heading each, exactly one `Tier:` line, a JavaScript recipe
built from `references/api.md` calls, `Read-back:` for T1 and T2, and `Approval:`
plus one `// GATE` line for T2.

## Stop and hand over

- A sign-in wall, a password field, a CAPTCHA or an "unusual activity" page: call
  `await task.handOff()`, end the round, and say what the user must do.

## Pacing

- At most 6 browser actions a minute, and 2 s or more between navigations. Add
  this site's own limits after the first real pass.

## Research

- @URL@ (observed @DATE@; landing view and the notes above as written on that date).
'''


def fail(message: str) -> int:
    print("new_pack: " + message, file=sys.stderr)
    return 2


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Scaffold a new ego-browser site pack.")
    parser.add_argument("--site", required=True, help="pack key: lowercase letters, digits, hyphens (e.g. acme)")
    parser.add_argument("--name", required=True, help='display name (e.g. "Acme Shop")')
    parser.add_argument("--url", required=True, help="an https URL the pack starts from")
    parser.add_argument("--action", default="open", help="starter action id (default: open)")
    parser.add_argument("--dry-run", action="store_true", help="print the changes, write nothing")
    args = parser.parse_args(argv)
    if not KEY.fullmatch(args.site or ""):
        return fail("--site must be lowercase letters, digits and hyphens: " + repr(args.site))
    if not KEY.fullmatch(args.action or ""):
        return fail("--action must be lowercase letters, digits and hyphens: " + repr(args.action))
    name = args.name.strip()
    if not name:
        return fail("--name must not be empty")
    raw_url = args.url.strip()
    parts = urllib.parse.urlsplit(raw_url)
    if parts.scheme != "https" or not parts.netloc or any(ch.isspace() for ch in raw_url):
        return fail("--url must be one https URL")

    pack_path = SITES_DIR / (args.site + ".md")
    table_text = TABLE_PATH.read_text(encoding="utf-8")
    table = json.loads(table_text)
    readme_text = README_PATH.read_text(encoding="utf-8")
    if pack_path.exists() or args.site in table["sites"]:
        return fail("site " + repr(args.site) + " already exists (pack file or tier entry)")
    if "references/sites/" + args.site + ".md" in readme_text:
        return fail("references/sites/" + args.site + ".md is already in the index")

    pack = (PACK.replace("@NAME@", name)
                .replace("@SITE@", args.site)
                .replace("@ACTION@", args.action)
                .replace("@URL@", raw_url)
                .replace("@HOST@", parts.netloc)
                .replace("@DATE@", date.today().isoformat()))
    if table_text.count(TABLE_ANCHOR) != 1:
        return fail("could not find the insertion point in tiers.json")
    entry = ('  "' + args.site + '": {' + NL
             + '   "' + args.action + '": "T0"' + NL
             + '  },' + NL)
    new_table = table_text.replace(TABLE_ANCHOR, entry + TABLE_ANCHOR, 1)
    json.loads(new_table)                      # never write a broken table
    if readme_text.count(README_ANCHOR) != 1:
        return fail("could not find the insertion point in references/sites/README.md")
    row = "| " + name + " | `references/sites/" + args.site + ".md` | none recorded yet |" + NL
    new_readme = readme_text.replace(README_ANCHOR, row + README_ANCHOR, 1)

    if args.dry_run:
        print("new_pack: would write " + str(pack_path.relative_to(SKILL_DIR)) + ", one tier entry and one index row")
        print(entry, end="")
        print(row, end="")
        return 0

    pack_path.write_text(pack, encoding="utf-8")
    TABLE_PATH.write_text(new_table, encoding="utf-8")
    README_PATH.write_text(new_readme, encoding="utf-8")
    print("new_pack: wrote references/sites/" + args.site + ".md, one tier entry and one index row")
    lint = subprocess.run([sys.executable, str(LINT_PATH), "--all"], capture_output=True, text=True)
    print(((lint.stdout or "") + (lint.stderr or "")).strip())
    return 0 if lint.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
