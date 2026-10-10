#!/usr/bin/env python3
"""personal-crew configure: the command line the personal-crew-conductor agent uses.

It changes the same files as the dashboard page, through the same validated code
(backend/*.py): the YouTube channel list, the source switches and added sources, a
Discover proposal, the briefing parameters and topics, the LinkedIn voice profile,
and the text of your own skills. Nothing else is writable: the allowlist, the
skill policy and every check are the page's own.

Two steps, always:

    python3 backend/configure.py preview <op> --args '<json>'
        prints the diff, the checks and the file's current sha. Writes nothing.
    python3 backend/configure.py apply <op> --args '<json>' --expect-sha <sha|none> \
        --approved "<Luis's words>"
        refuses without --approved, and refuses when the file changed since the
        preview (its sha is not --expect-sha). --approved is a latch the agent sets
        only after Luis said yes to that exact diff; it is not approval by itself.

    python3 backend/configure.py show <what>     read-only views (no --args needed)

Output is JSON on stdout. Exit codes: 0 ok · 1 refused (PanelError) · 2 usage.
No network, no shell, nothing outside this app folder.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if sys.path and Path(sys.path[0]).resolve() == _HERE:
    sys.path.pop(0)                     # never let backend/*.py shadow a top-level module
sys.path.insert(0, str(_HERE.parent))

from backend import status as S  # noqa: E402
from backend.core import APP_ROOT, PanelError, lock_for  # noqa: E402
from backend.panel import Panel  # noqa: E402

ARGS_MAX = 640_000
SHOW = ("overview", "channels", "sources", "discover", "params", "skills", "edits", "health", "safety")


def _need(a: dict, *keys: str) -> None:
    missing = [k for k in keys if k not in a]
    if missing:
        raise PanelError("bad_args", "Missing in --args: " + ", ".join(missing), 2)


def _ops(panel: Panel):
    """op -> (allowed keys, rel_of(args) for the sha check, preview(args, base), apply(args, base))."""
    ch, src, par, sk = panel.channels, panel.sources, panel.params, panel.skills
    return {
        "channel.add": ({"input", "name"}, lambda a: "data/briefing/youtube-channels.json",
                        lambda a, b: ch.add(a["input"], a.get("name"), dry=True), lambda a, b: ch.add(a["input"], a.get("name"))),
        "channel.remove": ({"key"}, lambda a: "data/briefing/youtube-channels.json",
                           lambda a, b: ch.remove(a["key"], dry=True), lambda a, b: ch.remove(a["key"])),
        "channel.enable": ({"key", "enabled"}, lambda a: "data/briefing/youtube-channels.json",
                           lambda a, b: ch.set_enabled(a["key"], a["enabled"], dry=True), lambda a, b: ch.set_enabled(a["key"], a["enabled"])),
        "source.toggle": ({"id", "on"}, lambda a: "data/briefing/source-overrides.json",
                          lambda a, b: src.set_toggle(a["id"], a["on"], dry=True), lambda a, b: src.set_toggle(a["id"], a["on"])),
        "source.add": ({"name", "url", "category", "kind"}, lambda a: "data/briefing/source-overrides.json",
                       lambda a, b: src.add(a.get("name"), a["url"], a.get("category"), a.get("kind"), dry=True),
                       lambda a, b: src.add(a.get("name"), a["url"], a.get("category"), a.get("kind"))),
        "source.remove": ({"id"}, lambda a: "data/briefing/source-overrides.json",
                          lambda a, b: src.remove(a["id"], dry=True), lambda a, b: src.remove(a["id"])),
        "source.enable": ({"id", "on"}, lambda a: "data/briefing/source-overrides.json",
                          lambda a, b: src.set_added_enabled(a["id"], a["on"], dry=True), lambda a, b: src.set_added_enabled(a["id"], a["on"])),
        "discover.accept": ({"file", "url", "category", "name"},
                            lambda a: _accept_rel(panel, a),
                            lambda a, b: panel.accept(a["file"], a["url"], a.get("category"), a.get("name"), dry=True)["result"],
                            lambda a, b: panel.accept(a["file"], a["url"], a.get("category"), a.get("name"))),
        "param.save": ({"id", "value"}, lambda a: par._plan(a["id"], a["value"])[0],
                       lambda a, b: par.preview(a["id"], a["value"], b), lambda a, b: par.save(a["id"], a["value"], b)),
        "skill.save": ({"path", "content"}, lambda a: sk._target(a["path"])[0],
                       lambda a, b: sk.preview(a["path"], a["content"], b), lambda a, b: sk.save(a["path"], a["content"], b)),
    }


def _accept_rel(panel: Panel, a: dict) -> str:
    from backend.sources import is_youtube  # noqa: PLC0415
    row = panel.sources.proposal_row(a.get("file"), a.get("url"))
    return "data/briefing/youtube-channels.json" if is_youtube(row["url"]) else "data/briefing/source-overrides.json"


REQUIRED = {"channel.add": ("input",), "channel.remove": ("key",), "channel.enable": ("key", "enabled"),
            "source.toggle": ("id", "on"), "source.add": ("url",), "source.remove": ("id",), "source.enable": ("id", "on"),
            "discover.accept": ("file", "url"), "param.save": ("id", "value"), "skill.save": ("path", "content")}


def show(panel: Panel, what: str):
    return {"overview": panel.overview, "channels": panel.channels.view, "sources": panel.sources.view,
            "discover": panel.discover, "params": panel.params_view, "skills": panel.skills.list,
            "edits": panel.journal.overview, "health": lambda: S.health(panel.root),
            "safety": lambda: panel.params_view()["safety"]}[what]()


def run(argv: list[str] | None = None, root: Path = APP_ROOT) -> tuple[int, dict]:
    ap = argparse.ArgumentParser(prog="configure.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show")
    s.add_argument("what", choices=SHOW)
    s.add_argument("--path", help="with 'skills': read this file instead of listing")
    for name in ("preview", "apply"):
        p = sub.add_parser(name)
        p.add_argument("op", choices=sorted(REQUIRED))
        p.add_argument("--args", default="{}", help="JSON object with the op's fields")
        p.add_argument("--args-file", help="read the JSON object from this file (for long skill text)")
        if name == "apply":
            p.add_argument("--expect-sha", required=True, help="base_sha from the preview, or 'none' for a new file")
            p.add_argument("--approved", default="", help="Luis's yes to this exact diff, in his words")
    try:
        ns = ap.parse_args(argv)
    except SystemExit as exc:
        return 2, {"error": "usage", "code": "usage", "exit": exc.code}
    panel = Panel(root)
    try:
        if ns.cmd == "show":
            if ns.what == "skills" and ns.path:
                return 0, panel.skills.read(ns.path)
            return 0, show(panel, ns.what)
        try:
            raw = Path(ns.args_file).read_text(encoding="utf-8") if ns.args_file else ns.args
        except (OSError, UnicodeDecodeError) as exc:
            raise PanelError("bad_args", f"--args-file could not be read ({type(exc).__name__}).", 2) from None
        if len(raw) > ARGS_MAX:
            raise PanelError("too_large", "--args is too large.", 2)
        try:
            a = json.loads(raw, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
        except ValueError:
            raise PanelError("bad_args", "--args is not valid JSON.", 2) from None
        if not isinstance(a, dict):
            raise PanelError("bad_args", "--args must be a JSON object.", 2)
        allowed, rel_of, do_preview, do_apply = _ops(panel)[ns.op]
        extra = set(a) - allowed
        if extra:
            raise PanelError("bad_args", "Unknown fields in --args: " + ", ".join(sorted(extra)), 2)
        _need(a, *REQUIRED[ns.op])
        rel = rel_of(a)
        base = panel.journal.current_sha(rel)
        if ns.cmd == "preview":
            out = do_preview(a, base)
            return 0, {"op": ns.op, "path": rel, "base_sha": base, **{k: v for k, v in out.items() if k != "path"},
                       "next": "Show Luis this diff. Only after his yes, run apply with --expect-sha "
                               f"{base or 'none'} and his words in --approved."}
        if len((ns.approved or "").strip()) < 3:
            raise PanelError("not_approved", "Refused: no recorded yes from Luis (--approved \"<his words>\").", 1)
        expect = None if ns.expect_sha.strip().lower() == "none" else ns.expect_sha.strip()
        with lock_for(panel.root / rel):              # the page cannot write between check and save
            base = panel.journal.current_sha(rel)
            if base != expect:
                raise PanelError("stale", f"{rel} changed since the preview. Run preview again and show Luis the new diff.", 1)
            check = do_preview(a, base)               # the same checks the page runs before a save
            if check.get("errors"):
                raise PanelError("invalid", "Not saved: " + " ".join(check["errors"]), 1)
            result = do_apply(a, base)
        return 0, {"op": ns.op, "path": rel, "applied": True, "new_sha": panel.journal.current_sha(rel),
                   "approved": ns.approved.strip()[:300], "result_keys": sorted(result) if isinstance(result, dict) else None}
    except PanelError as e:
        return (2 if e.status == 2 else 1), {"error": e.message, "code": e.code}


def main(argv: list[str] | None = None) -> int:
    code, out = run(argv)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
