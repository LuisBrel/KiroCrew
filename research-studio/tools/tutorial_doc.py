#!/usr/bin/env python3
"""Render the reference half of docs/TUTORIAL.md from the TUTORIAL block in ui/presentation.mjs.

The in-app tour, How it works, field help and tooltips read the same block, so the
document and the interface cannot drift: tests/test_tutorial.py runs --check.

  python tools/tutorial_doc.py --check   # exit 1 when docs/TUTORIAL.md is out of date
  python tools/tutorial_doc.py --write   # rewrite only the generated section
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BEGIN = '<!-- BEGIN GENERATED from ui/presentation.mjs TUTORIAL. Edit the source, then run: python tools/tutorial_doc.py --write -->'
END = '<!-- END GENERATED -->'


def load(root: Path = ROOT) -> dict:
    text = (root / 'ui/presentation.mjs').read_text(encoding='utf-8')
    start = text.index('/* TUTORIAL-JSON-BEGIN */') + len('/* TUTORIAL-JSON-BEGIN */')
    return json.loads(text[start:text.index('/* TUTORIAL-JSON-END */', start)])


def cell(text: str) -> str:
    return text.replace('|', '\\|').replace('\n', ' ')


def render(t: dict) -> str:
    total = len(t['tour'])
    out = [BEGIN, '', '## Reference: the guided tour', '',
           f"The app shows these {total} steps in the tour dialog. On first run a banner offers it (**{t['ui']['invite_start']}** or **{t['ui']['skip']}**). "
           f"**Close** keeps your place and the banner then offers **{t['ui']['resume']}**; How it works can restart it at any time.", '']
    for i, s in enumerate(t['tour'], 1):
        out += [f"### Step {i} of {total}: {s['title']}", '', s['body'], '', f"> {s['note']}", '', f"{s['where']} The step's button: **{s['cta']}**.", '']
    out += ['## Reference: How it works', '']
    out += [f"{i}. **{s['title']}.** {s['body']}" for i, s in enumerate(t['howItWorks'], 1)]
    out += ['', '## Reference: tooltips', '',
            'Hover a control, or reach it with Tab, to see this text. Escape hides it. Screen readers read it as the control\'s description.', '',
            '| Control | What it does |', '|---|---|']
    out += [f"| {cell(v['control'])} | {cell(v['text'])} |" for v in t['tips'].values()]
    out += ['', '## Reference: field help', '', 'Shown under **Help:** beside these form fields.', '', '| Field | Help |', '|---|---|']
    names = {'model_standalone': 'model (standalone controller)'}
    out += [f"| {cell(names.get(k, k))} | {cell(v)} |" for k, v in t['fieldHelp'].items()]
    out += ['', END]
    return '\n'.join(out) + '\n'


def current(path: Path) -> tuple[str, str, str]:
    doc = path.read_text(encoding='utf-8')
    if BEGIN not in doc or END not in doc:
        raise ValueError('docs/TUTORIAL.md has no generated section markers')
    head, rest = doc.split(BEGIN, 1)
    body, tail = rest.split(END, 1)
    return head, BEGIN + body + END + '\n', tail.lstrip('\n')


def check(root: Path = ROOT) -> bool:
    _, generated, _ = current(root / 'docs/TUTORIAL.md')
    return generated == render(load(root))


def write(root: Path = ROOT) -> None:
    path = root / 'docs/TUTORIAL.md'
    head, _, tail = current(path)
    path.write_bytes((head + render(load(root)) + tail).encode('utf-8'))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true')
    group.add_argument('--write', action='store_true')
    args = parser.parse_args()
    if args.write:
        write(); print('docs/TUTORIAL.md generated section updated.')
        return
    if not check():
        print('docs/TUTORIAL.md is out of date with ui/presentation.mjs. Run: python tools/tutorial_doc.py --write', file=sys.stderr)
        raise SystemExit(1)
    print('docs/TUTORIAL.md matches ui/presentation.mjs.')


if __name__ == '__main__':
    main()
