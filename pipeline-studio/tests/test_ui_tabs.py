"""Production tab lists (R31 U): one ARIA pattern, arrow-key roving, no duplicated chrome.

production/tabs.mjs runs under node directly. The production shell (production/studio.mjs) runs
under node with a small React stand-in and its five tab pages replaced by stubs, so the shell's
own wiring is what runs. No browser, no network.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
DIST = APP / "ui" / "dist"
PRODUCTION = DIST / "production"
NODE = shutil.which("node")

# Just what production/studio.mjs uses: createElement, useState, useRef, re-rendered by hand.
REACT_STUB = r"""
const hooks = [];
let index = 0;
export function createElement(type, props, ...children) {
  return {type, props: props || {}, children: children.flat(Infinity).filter(c => c !== null && c !== undefined && c !== false && c !== true)};
}
export function useState(initial) {
  const i = index++;
  if (!(i in hooks)) hooks[i] = typeof initial === 'function' ? initial() : initial;
  return [hooks[i], next => { hooks[i] = typeof next === 'function' ? next(hooks[i]) : next; }];
}
export function useRef(initial) { const i = index++; if (!(i in hooks)) hooks[i] = {current: initial}; return hooks[i]; }
const expand = n => n && typeof n === 'object'
  ? (typeof n.type === 'function' ? expand(n.type({...n.props, children: n.children})) : {...n, children: n.children.map(expand)})
  : n;
export function __render(Component) { index = 0; return expand(createElement(Component, null)); }
"""
PAGE_STUB = "export default function Stub() { return {type: 'div', props: {className: 'stub-%s'}, children: []}; }\n"
SHELL_SCRIPT = r"""
const R = await import('react');
const {default: Shell} = await import('./ui/studio.mjs');
const find = (n, pred, out = []) => { if (n && typeof n === 'object') { if (pred(n)) out.push(n); for (const c of n.children || []) find(c, pred, out); } return out; };
const text = n => typeof n === 'string' ? n : (n.children || []).map(text).join('');
let tree = R.__render(Shell);
const tabs = () => find(tree, n => n.props.role === 'tab');
const state = () => tabs().map(t => [text(t), t.props['aria-selected'], t.props.tabIndex, t.props['data-tab'], t.props['aria-pressed'] ?? null]);
const page = () => find(tree, n => typeof n.props.className === 'string' && n.props.className.startsWith('stub-')).map(n => n.props.className);
const focused = [];
const press = key => {
  let prevented = false;
  const list = find(tree, n => n.props.role === 'tablist')[0];
  list.props.onKeyDown({key, preventDefault() { prevented = true; }, currentTarget: {querySelector: sel => ({focus() { focused.push(sel); }})}});
  tree = R.__render(Shell);
  return [key, prevented, tabs().filter(t => t.props['aria-selected'] === true).map(text), page()];
};
const start = state();
const steps = ['ArrowRight', 'ArrowRight', 'ArrowLeft', 'ArrowLeft', 'ArrowLeft', 'Home', 'End', 'ArrowRight', 'Enter', 'ArrowDown'].map(press);
tabs()[2].props.onClick();
tree = R.__render(Shell);
const clicked = [tabs().filter(t => t.props['aria-selected'] === true).map(text), page()];
const lists = find(tree, n => n.props.role === 'tablist').map(n => n.props['aria-label']);
const brand = find(tree, n => n.props.className === 'vps-brand')[0];
const brandClasses = find(brand, n => typeof n.props.className === 'string').map(n => n.props.className);
process.stdout.write(JSON.stringify({start, steps, focused, clicked, lists, brandClasses, brandText: text(brand)}));
"""


def node(script: str, cwd: Path) -> dict:
    proc = subprocess.run([NODE, "--input-type=module", "-e", script], cwd=cwd, capture_output=True,
                          text=True, encoding="utf-8", timeout=30)
    if proc.returncode != 0:
        raise AssertionError(proc.stderr[-2000:])
    return json.loads(proc.stdout)


@unittest.skipIf(NODE is None, "node is needed to load the page modules")
class Tabs(unittest.TestCase):
    def test_next_tab_roves_with_the_arrow_keys_home_and_end(self):
        url = (PRODUCTION / "tabs.mjs").resolve().as_uri()
        out = node(f"""
const m = await import({json.dumps(url)});
const ids = ['a', 'b', 'c'];
const keys = ['ArrowRight', 'ArrowLeft', 'Home', 'End', 'ArrowDown', 'ArrowUp', 'Enter', ' ', 'Tab'];
const table = Object.fromEntries(ids.map(id => [id, keys.map(k => m.nextTab(ids, id, k))]));
process.stdout.write(JSON.stringify({{table, props: [m.tabProps('a', 'a'), m.tabProps('b', 'a')]}}));
""", APP)
        self.assertEqual(out["table"], {
            "a": ["b", "c", "a", "c", None, None, None, None, None],
            "b": ["c", "a", "a", "c", None, None, None, None, None],
            "c": ["a", "b", "a", "c", None, None, None, None, None],
        })
        self.assertEqual(out["props"], [
            {"role": "tab", "aria-selected": True, "tabIndex": 0, "data-tab": "a"},
            {"role": "tab", "aria-selected": False, "tabIndex": -1, "data-tab": "b"},
        ])

    def test_the_key_handler_selects_and_focuses_the_next_tab(self):
        url = (PRODUCTION / "tabs.mjs").resolve().as_uri()
        out = node(f"""
const m = await import({json.dumps(url)});
const picked = [], focused = [];
const event = key => {{ const e = {{key, prevented: false, preventDefault() {{ e.prevented = true; }},
  currentTarget: {{querySelector: sel => ({{focus() {{ focused.push(sel); }}}})}}}}; return e; }};
const handler = m.tabListKeyDown(['runs', 'outputs', 'ai'], 'runs', id => picked.push(id));
const results = ['ArrowLeft', 'End', 'x'].map(key => {{ const e = event(key); handler(e); return e.prevented; }});
process.stdout.write(JSON.stringify({{picked, focused, results}}));
""", APP)
        self.assertEqual(out["picked"], ["ai", "ai"])
        self.assertEqual(out["focused"], ['[data-tab="ai"]', '[data-tab="ai"]'])
        self.assertEqual(out["results"], [True, True, False])

    def test_the_production_shell_tablist_roves_and_keeps_one_aria_pattern(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            react = root / "node_modules" / "react"
            react.mkdir(parents=True)
            (react / "package.json").write_text(json.dumps({"name": "react", "type": "module", "main": "index.js"}), encoding="utf-8")
            (react / "index.js").write_text(REACT_STUB, encoding="utf-8")
            ui = root / "ui"
            ui.mkdir()
            shutil.copyfile(PRODUCTION / "studio.mjs", ui / "studio.mjs")
            shutil.copyfile(PRODUCTION / "tabs.mjs", ui / "tabs.mjs")
            for name, stub in (("page.mjs", "workflows"), ("history.mjs", "history"),
                               ("storyboard.mjs", "storyboard"), ("compare.mjs", "compare"),
                               ("gates_review.mjs", "review"), ("publish.mjs", "publish"),
                               ("analytics.mjs", "analytics")):  # R31 G, P10, L11: tabs five to seven
                (ui / name).write_text(PAGE_STUB % stub, encoding="utf-8")
            out = node(SHELL_SCRIPT, root)
        self.assertEqual(out["start"], [
            ["Creative workflows", True, 0, "workflows", None],
            ["History & biography", False, -1, "history", None],
            ["Storyboard", False, -1, "storyboard", None],
            ["Compare", False, -1, "compare", None],
            ["Gates & review", False, -1, "review", None],
            ["Publish", False, -1, "publish", None],
            ["Analytics", False, -1, "analytics", None],
        ])
        self.assertEqual(out["steps"], [
            ["ArrowRight", True, ["History & biography"], ["stub-history"]],
            ["ArrowRight", True, ["Storyboard"], ["stub-storyboard"]],
            ["ArrowLeft", True, ["History & biography"], ["stub-history"]],
            ["ArrowLeft", True, ["Creative workflows"], ["stub-workflows"]],
            ["ArrowLeft", True, ["Analytics"], ["stub-analytics"]],
            ["Home", True, ["Creative workflows"], ["stub-workflows"]],
            ["End", True, ["Analytics"], ["stub-analytics"]],
            ["ArrowRight", True, ["Creative workflows"], ["stub-workflows"]],
            ["Enter", False, ["Creative workflows"], ["stub-workflows"]],
            ["ArrowDown", False, ["Creative workflows"], ["stub-workflows"]],
        ])
        self.assertEqual(out["focused"], [f'[data-tab="{t}"]' for t in (
            "history", "storyboard", "history", "workflows", "analytics", "workflows", "analytics", "workflows")])
        self.assertEqual(out["clicked"], [["Storyboard"], ["stub-storyboard"]])
        self.assertEqual(out["lists"], ["Production workspace"])
        # The duplicated chrome is gone, not hidden: the brand holds only its two lines of text.
        self.assertEqual(out["brandClasses"], ["vps-brand", "vps-name", "vps-hint"])
        self.assertEqual(out["brandText"], "Production studioOne workspace · model-first creation and researched stories")


class OnePattern(unittest.TestCase):
    def test_tabs_use_aria_selected_and_navigation_uses_aria_current(self):
        # Tabs (role=tab) carry aria-selected only, from tabs.mjs; never aria-pressed. The sidebar is
        # navigation: aria-current="page", never aria-selected. storyboard.mjs (R31 T6's) is not read.
        for name in ("studio.mjs", "page.mjs", "compare.mjs", "history.mjs"):
            text = (PRODUCTION / name).read_text(encoding="utf-8")
            with self.subTest(module=name):
                self.assertEqual(re.findall(r"""role: ["']tab["']""", text), [])
                self.assertEqual([line for line in text.splitlines() if "tabProps(" in line and "aria-pressed" in line], [])
        uses = {name: len(re.findall(r"\.\.\.tabProps\(id, tab\)", (PRODUCTION / name).read_text(encoding="utf-8")))
                for name in ("studio.mjs", "page.mjs")}
        self.assertEqual(uses, {"studio.mjs": 1, "page.mjs": 1})
        keyed = {name: len(re.findall(r"onKeyDown: tabListKeyDown\(", (PRODUCTION / name).read_text(encoding="utf-8")))
                 for name in ("studio.mjs", "page.mjs")}
        self.assertEqual(keyed, {"studio.mjs": 1, "page.mjs": 1})
        for name in ("studio.mjs", "page.mjs"):
            with self.subTest(module=name):
                self.assertIn('import { tabListKeyDown, tabProps } from "./tabs.mjs";', (PRODUCTION / name).read_text(encoding="utf-8"))
        sidebar = (DIST / "studio.mjs").read_text(encoding="utf-8")
        self.assertIn("btn.setAttribute('aria-current', 'page')", sidebar)
        self.assertNotIn("aria-selected", sidebar)
        self.assertNotIn('vps-tab[aria-pressed', (PRODUCTION / "studio.mjs").read_text(encoding="utf-8"))
        self.assertIn('.vps-tab[aria-selected="true"]', (PRODUCTION / "studio.mjs").read_text(encoding="utf-8"))

    def test_the_chrome_css_used_to_hide_is_removed_from_the_code(self):
        for path in (PRODUCTION / "studio.mjs", PRODUCTION / "page.mjs", DIST / "pipeline-studio.css"):
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertEqual(re.findall(r"vps-mark|vpc-logo", text), [])
        css = (DIST / "pipeline-studio.css").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"\.ps-production [^{]*\{[^}]*display:\s*none", css), [])


if __name__ == "__main__":
    unittest.main()
