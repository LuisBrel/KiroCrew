"""A multi-level language programme as one HTML file per CEFR level plus an index (ruling).

``split_program(contract)`` cuts the contract into an index part (front matter, level-free units,
programme-wide reference, assessment, governance) and one part per level (that level's units,
grammar and lexicon references, level lessons of mixed references, listening studios, glossary
entries and prerequisites).  Each part is a contract of its own, so the unchanged coverage gate
runs on every file; ``map`` translates each part's pointers back to the full contract, and
``check_split`` proves that every learner text leaf of the full contract lands in a part with the
same text.  ``render_program`` writes ``index.html``, ``<LEVEL>.html``, the part contracts
(``<name>.study_package.json``, the gate's input) and ``levels.json``.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from .common import esc

LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
SPLIT_KEYS = ("units", "reference_sections", "listening_studios", "glossary", "lexical_prerequisites")
LEVEL_META = ("course_name", "course_code", "course_type", "institution", "language", "target_language")
_LEAD = re.compile(r"^\s*(A1|A2|B1|B2|C1|C2)\b")


def item_level(x) -> str | None:
    """CEFR level of a list entry: its ``level`` field, else a leading level in its title/unit."""
    if not isinstance(x, dict):
        return None
    lv = x.get("level")
    if isinstance(lv, str) and lv.strip() in LEVELS:
        return lv.strip()
    for k in ("title", "unit"):
        v = x.get(k)
        if isinstance(v, str):
            m = _LEAD.match(v)
            if m:
                return m.group(1)
    return None


def program_levels(contract: dict) -> list[str]:
    seen = {item_level(u) for u in contract.get("units") or []}
    return [lv for lv in LEVELS if lv in seen]


class Part:
    def __init__(self, name: str, label: str):
        self.name, self.label = name, label
        self.contract: dict = {}
        self.map: list[tuple[str, str]] = []      # (part pointer prefix, full pointer prefix)

    def add(self, key, value, full_ptr):
        lst = self.contract.setdefault(key, [])
        lst.append(value)
        sub = f"/{key}/{len(lst) - 1}"
        self.map.append((sub, full_ptr))
        return sub

    def to_full(self, ptr: str) -> str:
        for sub, full in self._sorted():
            if ptr == sub or ptr.startswith(sub + "/"):
                return full + ptr[len(sub):]
        return ptr

    def _sorted(self):
        if getattr(self, "_cache", None) is None or len(self._cache) != len(self.map):
            self._cache = sorted(self.map, key=lambda m: -len(m[0]))
        return self._cache


def split_program(contract: dict) -> list[Part]:
    """Index part first, then one part per level present (pointer maps filled)."""
    levels = program_levels(contract)
    index = Part("index", "Overview")
    parts = {lv: Part(lv, lv) for lv in levels}
    meta = contract.get("meta") if isinstance(contract.get("meta"), dict) else {}
    for p in parts.values():
        if "schema_version" in contract:
            p.contract["schema_version"] = contract["schema_version"]
        p.contract["meta"] = {k: meta[k] for k in LEVEL_META if k in meta}
    for key, value in contract.items():
        if key not in SPLIT_KEYS or not isinstance(value, list):
            index.contract[key] = value
            continue
        for i, item in enumerate(value):
            lessons = item.get("lessons") if isinstance(item, dict) else None
            if key == "reference_sections" and item_level(item) is None and isinstance(lessons, list) \
                    and any(item_level(x) in parts for x in lessons):
                groups = {}
                for li, les in enumerate(lessons):
                    lv = item_level(les)
                    groups.setdefault(lv if lv in parts else "index", []).append(li)
                for name, idxs in groups.items():
                    part = index if name == "index" else parts[name]
                    shell = {k: v for k, v in item.items() if k != "lessons"}
                    shell["lessons"] = [lessons[li] for li in idxs]
                    sub = part.add(key, shell, f"/{key}/{i}")
                    for nj, li in enumerate(idxs):
                        part.map.append((f"{sub}/lessons/{nj}", f"/{key}/{i}/lessons/{li}"))
                continue
            lv = item_level(item)
            (parts[lv] if lv in parts else index).add(key, item, f"/{key}/{i}")
    return [index] + [parts[lv] for lv in levels]


def _leaves(contract):
    from ..learner_view import _flatten, exclusion_rule, pointer
    for rel, val in _flatten(contract):
        if isinstance(val, str) and val.strip() and not exclusion_rule(rel):
            yield pointer(rel), val


def check_split(contract: dict, parts: list[Part]) -> dict:
    """Every learner text leaf of ``contract`` is in some part, with the same text."""
    full = dict(_leaves(contract))
    seen, changed = Counter(), []
    for p in parts:
        for ptr, val in _leaves(p.contract):
            fp = p.to_full(ptr)
            if full.get(fp) != val:
                changed.append({"part": p.name, "pointer": ptr, "full": fp})
            else:
                seen[fp] += 1
    missing = [f for f in full if f not in seen]
    return {"ok": not missing and not changed, "text_leaves": len(full), "covered": len(full) - len(missing),
            "missing": len(missing), "changed": len(changed), "in_several_files": sum(n > 1 for n in seen.values()),
            "missing_ids": missing[:50], "changed_ids": changed[:50],
            "per_part": {p.name: sum(1 for _ in _leaves(p.contract)) for p in parts}}


def _file(name: str) -> str:
    return "index.html" if name == "index" else f"{name}.html"


def program_nav(prog: dict) -> str:
    links = []
    for f in prog["files"]:
        cur = ' aria-current="page"' if f["name"] == prog["current"] else ""
        links.append(f'<a href="{esc(_file(f["name"]))}"{cur}>{esc(f["label"])}</a>')
    out = f'<nav class="program" aria-label="Programme levels"><b class="k">Programme</b> {" ".join(links)}</nav>'
    if prog["current"] != "index":
        return out
    cards = []
    for f in prog["files"]:
        if f["name"] == "index":
            continue
        units = "".join(f"<li>{esc(t)}</li>" for t in f.get("units", []))
        nu, nl = f.get("n_units", 0), f.get("n_lessons", 0)
        count = f'{nu} unit{"" if nu == 1 else "s"} · {nl} lesson{"" if nl == 1 else "s"}'
        cards.append(f'<div class="lvcard"><h3><a href="{esc(_file(f["name"]))}">{esc(f["label"])}</a></h3>'
                     f'<p class="n">{count}</p><ul>{units}</ul></div>')
    return out + f'<nav class="levels" aria-label="Levels"><div class="lvcards">{"".join(cards)}</div></nav>'


def program_tail(prog: dict) -> str:
    """Index only: the grammar companion across all levels, as links into the level files."""
    if prog["current"] != "index" or not prog.get("grammar"):
        return ""
    groups = []
    for lv, items in prog["grammar"]:
        lis = "".join(f'<li><a href="{esc(_file(lv))}#{esc(sid)}">{esc(t)}</a></li>' for sid, t in items)
        groups.append(f'<div><h3>{esc(lv)}</h3><ol>{lis}</ol></div>')
    return (f'<nav class="companion" aria-label="Grammar companion"><h2>Grammar companion</h2>'
            f'<div class="lvcards">{"".join(groups)}</div></nav>')


def render_program(contract: dict, out_dir, *, course_type=None, engines=None) -> dict:
    from .. import render as R
    from ..learner_view import learner_view
    from .language import _GRAMMAR
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    parts = split_program(contract)
    split = check_split(contract, parts)
    views = {p.name: learner_view(p.contract, course_type=course_type) for p in parts}
    base = views["index"]["meta"]["title"]
    files, grammar = [], []
    for p in parts:
        v = views[p.name]
        lessons = sum(len(u["sections"]) for u in v["units"])
        files.append({"name": p.name, "label": p.label, "n_units": len(v["units"]), "n_lessons": lessons,
                      "units": [f'{u.get("number") or ""} {u.get("title") or ""}'.strip() for u in v["units"]]})
        if p.name != "index":
            items = [(s["id"], s.get("title") or "") for part in v["back"] if _GRAMMAR.search(part.get("title") or "")
                     for s in part["sections"]]
            if items:
                grammar.append((p.name, items))
    manifest = {"split": split, "files": []}
    for p in parts:
        v = views[p.name]
        v["meta"]["title"] = base if p.name == "index" else f"{base} · {p.label}"
        v["meta"]["program"] = {"current": p.name, "files": files, "grammar": grammar}
        page = R.render_guide(v, engines=engines)
        html_path, cpath = out_dir / _file(p.name), out_dir / f"{p.name}.study_package.json"
        html_path.write_text(page, encoding="utf-8", newline="\n")
        cpath.write_text(json.dumps(p.contract, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        manifest["files"].append({"name": p.name, "html": str(html_path), "contract": str(cpath),
                                  "bytes": len(page.encode("utf-8")), "atoms": v["meta"]["atoms"],
                                  "map": p.map})
    (out_dir / "levels.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n",
                                         encoding="utf-8", newline="\n")
    return manifest
