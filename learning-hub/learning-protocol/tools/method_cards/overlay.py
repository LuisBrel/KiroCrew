"""Per-course method-card overlays: ``LP/input/<course>/method_cards.json``.

An overlay is authored text (label ``authored-R15``) that sits next to a contract and never edits
it.  It names the contracts it applies to (``applies_to``: course codes), its cards (each covers
contract items by key, see ``discover``) and its build-time Python checks (each tied to one worked
example).  ``output`` / ``code_sha256`` / ``status`` on a check are written by
``python -m tools.method_cards build <course> --write``; everything else is authored.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

LP = Path(__file__).resolve().parents[2]
SCHEMA = "method-cards/1"
LABEL = "authored-R15"
CARD_FIELDS = ("id", "section", "title", "covers", "when", "steps", "checks", "pitfalls", "example", "sheet")


class MethodCardError(ValueError):
    """An overlay is malformed, stale, or a computed number disagrees with the card."""


def code_sha(code: str) -> str:
    return hashlib.sha256(code.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def overlay_dirs() -> list[Path]:
    """``LP/input`` plus any folders in ``METHOD_CARDS_DIRS`` (os.pathsep-separated; tests use it)."""
    dirs = [LP / "input"]
    for p in os.environ.get("METHOD_CARDS_DIRS", "").split(os.pathsep):
        if p.strip():
            dirs.insert(0, Path(p.strip()))
    return dirs


def overlay_files() -> list[Path]:
    out = []
    for d in overlay_dirs():
        if d.is_file() and d.name.endswith(".json"):
            out.append(d)
        elif d.is_dir():
            out += sorted(p for p in d.glob("*/method_cards.json") if p.is_file())
            if (d / "method_cards.json").is_file():
                out.append(d / "method_cards.json")
    return out


_CACHE: dict = {}


def load(path) -> dict:
    """Load and validate one overlay (cached by path + mtime)."""
    path = Path(path)
    st = path.stat()
    key = (str(path), st.st_mtime_ns, st.st_size)
    if key in _CACHE:
        return _CACHE[key]
    data = json.loads(path.read_text(encoding="utf-8"))
    problems = validate(data)
    if problems:
        raise MethodCardError(f"{path}: " + "; ".join(problems[:8]))
    data["_path"] = str(path)
    _CACHE[key] = data
    return data


def validate(data: dict) -> list[str]:
    p = []
    if not isinstance(data, dict):
        return ["overlay is not an object"]
    if data.get("schema") != SCHEMA:
        p.append(f"schema must be {SCHEMA!r}")
    if data.get("label") != LABEL:
        p.append(f"label must be {LABEL!r}")
    if not data.get("applies_to"):
        p.append("applies_to is empty")
    ids = set()
    for i, c in enumerate(data.get("cards") or []):
        miss = [f for f in CARD_FIELDS if not c.get(f)]
        if miss:
            p.append(f"card {c.get('id') or i}: missing {', '.join(miss)}")
        if c.get("id") in ids:
            p.append(f"duplicate card id {c.get('id')}")
        ids.add(c.get("id"))
    cids = set()
    for i, k in enumerate(data.get("checks") or []):
        for f in ("id", "section", "example", "code", "claims"):
            if not k.get(f):
                p.append(f"check {k.get('id') or i}: missing {f}")
        if k.get("id") in cids:
            p.append(f"duplicate check id {k.get('id')}")
        cids.add(k.get("id"))
        for cl in k.get("claims") or []:
            if not isinstance(cl, dict) or not cl.get("var") or not cl.get("text"):
                p.append(f"check {k.get('id')}: a claim needs var and text")
    return p


def codes(contract_or_view: dict) -> set[str]:
    meta = (contract_or_view or {}).get("meta") or {}
    out = {str(meta.get(k)).strip() for k in ("course_code", "course_name", "title") if meta.get(k)}
    return out


def overlay_for(contract_or_view: dict) -> dict | None:
    """The overlay whose ``applies_to`` names this contract's (or learner view's) course code."""
    want = codes(contract_or_view)
    if not want:
        return None
    for f in overlay_files():
        try:
            raw = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if want & {str(x) for x in raw.get("applies_to") or []}:
            return load(f)
    return None


def write(data: dict) -> None:
    """Write an overlay back (LF, UTF-8, stable key order of the file as authored)."""
    path = Path(data["_path"])
    body = {k: v for k, v in data.items() if not k.startswith("_")}
    path.write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    _CACHE.clear()
