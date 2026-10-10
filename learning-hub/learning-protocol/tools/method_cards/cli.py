"""Command line: ``python -B -m tools.method_cards <command>`` (cwd = learning-protocol).

    check  [slug ...] [--no-run]   coverage of every formula/procedure/rule + a fresh run of the checks
                                   prints  METHOD CARDS OK found=N carded=N missing=0
                                   and     PYTHON CHECKS OK examples=N verified=N unverified=0 ...
    build  slug ... [--write]      execute every check and lab now; --write records the outputs
    verify slug ...                execute and compare with the recorded outputs (exit 1 on drift)
    show   slug card              one card as Markdown (card id, lesson number or title)
    run    --code-file F [--claim var=text ...] [--shown TEXT]   ad-hoc check for the tutor

No slug = every course in LP/input that has a method-card overlay.  Exit 1 on any missing card,
failed check, claim not shown by its card, or recorded output that no longer matches.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import core, discover, overlay as ov, render_md, verify


def contract_path(slug: str) -> Path:
    p = Path(slug)
    return p if p.suffix == ".json" and p.is_file() else ov.LP / "input" / slug / "study_package.json"


def load_contract(slug: str) -> dict:
    return json.loads(contract_path(slug).read_text(encoding="utf-8"))


def in_scope() -> list[str]:
    out = []
    for d in sorted((ov.LP / "input").iterdir()):
        f = d / "study_package.json"
        if f.is_file():
            try:
                if ov.overlay_for(json.loads(f.read_text(encoding="utf-8"))):
                    out.append(d.name)
            except (ValueError, ov.MethodCardError):
                out.append(d.name)
    return out


def cmd_check(args) -> int:
    bad = 0
    for slug in args.slugs or in_scope():
        c = load_contract(slug)
        try:
            cov = core.check_coverage(c)
        except ov.MethodCardError as exc:
            print(f"{slug}: OVERLAY INVALID {exc}")
            bad += 1
            continue
        state = "OK" if not cov["missing"] and cov["overlay"] and not cov["stale_covers"] else "MISSING"
        print(f"{slug}: METHOD CARDS {state} found={cov['found']} carded={cov['carded']} missing={len(cov['missing'])}")
        for k in cov["missing"][:10] + [f"stale cover: {s}" for s in cov["stale_covers"][:10]]:
            print(f"    {k}")
        bad += state != "OK"
        if args.no_run or not cov["overlay"]:
            continue
        rep = core.build(ov.overlay_for(c), c, write=False)
        ex = core.check_coverage(c)["examples"]
        unver = len(ex["missing"])
        ok = not rep["errors"] and not unver
        print(f"{slug}: PYTHON CHECKS {'OK' if ok else 'FAILED'} examples={ex['found']} verified={ex['verified']} "
              f"unverified={unver} checks={rep['checks']} passed={rep['passed']} labs_run={rep['labs']['run']} "
              f"labs_matched={rep['labs']['matched']} labs_skipped={rep['labs']['skipped']}")
        for e in (rep["errors"] + ex["missing"])[:15]:
            print(f"    {e}")
        bad += not ok
    return 1 if bad else 0


def cmd_build(args, write: bool) -> int:
    bad = 0
    for slug in args.slugs:
        c = load_contract(slug)
        data = ov.overlay_for(c)
        if not data:
            print(f"{slug}: no overlay")
            bad += 1
            continue
        rep = core.build(data, c, write=write)
        print(f"{slug}: checks={rep['checks']} passed={rep['passed']} errors={len(rep['errors'])} "
              f"labs_run={rep['labs']['run']} matched={rep['labs']['matched']} skipped={rep['labs']['skipped']}"
              f"{' written=' + data['_path'] if write else ''}")
        for e in rep["errors"][:20]:
            print(f"    {e}")
        bad += bool(rep["errors"])
    return 1 if bad else 0


def cmd_show(args) -> int:
    c = load_contract(args.slug)
    data = ov.overlay_for(c)
    card = render_md.find_card(data, args.card) if data else None
    if card is None:
        print(f"no card {args.card!r} for {args.slug}")
        return 1
    print(render_md.card_markdown(card, data, c))
    return 0


def cmd_run(args) -> int:
    code = Path(args.code_file).read_text(encoding="utf-8")
    claims = []
    for spec in args.claim or []:
        var, _, text = spec.partition("=")
        claims.append({"var": var.strip(), "text": text.strip()})
    chk = {"id": "adhoc", "claims": claims}
    res = verify.run([{"id": "adhoc", "mode": "check", "code": code, "claims": claims}])["adhoc"]
    print(res.get("stdout", ""), end="")
    for cl in res.get("claims") or []:
        print(f"{'MATCH' if cl['ok'] else 'MISMATCH'} {cl['var']} = {cl.get('computed')} vs card {cl['text']!r}: {cl['why']}")
    probs = core.tie_problems(chk, args.shown) if args.shown is not None else []
    for p in probs:
        print("NOT SHOWN " + p)
    if res.get("error"):
        print("ERROR " + res["error"])
    return 0 if res.get("ok") and not probs else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tools.method_cards", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check")
    p.add_argument("slugs", nargs="*")
    p.add_argument("--no-run", action="store_true")
    for name in ("build", "verify"):
        p = sub.add_parser(name)
        p.add_argument("slugs", nargs="+")
        if name == "build":
            p.add_argument("--write", action="store_true")
    p = sub.add_parser("show")
    p.add_argument("slug")
    p.add_argument("card")
    p = sub.add_parser("run")
    p.add_argument("--code-file", required=True)
    p.add_argument("--claim", action="append")
    p.add_argument("--shown", default=None)
    args = ap.parse_args(argv)
    if args.cmd == "check":
        return cmd_check(args)
    if args.cmd in ("build", "verify"):
        return cmd_build(args, write=bool(getattr(args, "write", False)))
    if args.cmd == "show":
        return cmd_show(args)
    return cmd_run(args)


if __name__ == "__main__":
    sys.exit(main())
