#!/usr/bin/env python3
"""Check our vendored external skills/runtimes for upstream updates.

Run on demand; no scheduled job ships with this repository. Read-only: it
resolves the latest upstream version of every entry in ``upstream-sources.yaml``
(beside this script) and reports, in bulletpoints, what is behind. An entry
pinned by commit is never reported behind a tag: a commit and a tag cannot be
ordered without the network, so it shows as ``commit-pin`` instead.
``report <id>`` goes further -- it fetches the new version into a temp dir,
compares it with the vendored copy, and vets it with the NVIDIA SkillSpector
scanner. Nothing here downloads, installs or modifies the estate.

Usage:
    upstream_skill_check.py list
    upstream_skill_check.py check [--json]
    upstream_skill_check.py report <id> [--no-scan]

``local_paths`` resolve from the kirocrew_apps root (this script's parent's
parent); ``local_abs_paths`` are copies outside it and may start with ``~``.

Exit codes: 0 = all current, 1 = an update is available, 2 = a check failed to
run (any failed lookup, even when other entries are behind).
"""

from __future__ import annotations

import argparse
import filecmp
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - venv always has pyyaml
    print("ERROR: PyYAML is required (pip install pyyaml)", file=sys.stderr)
    raise SystemExit(2)

REPO_ROOT = Path(__file__).resolve().parents[1]  # kirocrew_apps root
REGISTRY = Path(__file__).resolve().with_name("upstream-sources.yaml")
SKILLSPECTOR = Path.home() / ".local" / "bin" / "skillspector"

SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)\Z")
COMMIT_RE = re.compile(r"[0-9a-f]{7,40}\Z")


def is_commit_pin(pin: str | None) -> bool:
    return bool(pin) and COMMIT_RE.match(pin.strip()) is not None


def skillspector_path() -> Path | None:
    found = shutil.which("skillspector")
    if found:
        return Path(found)
    return SKILLSPECTOR if SKILLSPECTOR.exists() else None


def semver_key(tag: str) -> tuple[int, int, int] | None:
    m = SEMVER_RE.match(tag.strip())
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def load_registry(path: Path = REGISTRY) -> list[dict[str, Any]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data.get("sources", [])


def _git(args: list[str], timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout
    )


def latest_github_tag(repo: str) -> str | None:
    res = _git(["ls-remote", "--tags", "--refs", f"https://github.com/{repo}.git"])
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or "git ls-remote failed")
    tags = [line.split("refs/tags/")[-1] for line in res.stdout.splitlines() if "refs/tags/" in line]
    tags = [t for t in tags if semver_key(t)]
    if not tags:
        return None
    return max(tags, key=lambda t: semver_key(t))


def latest_pypi(package: str) -> str | None:
    with urllib.request.urlopen(f"https://pypi.org/pypi/{package}/json", timeout=30) as fh:
        return json.load(fh)["info"]["version"]


def latest_npm(package: str) -> str | None:
    with urllib.request.urlopen(f"https://registry.npmjs.org/{package}", timeout=30) as fh:
        return json.load(fh).get("dist-tags", {}).get("latest")


def resolve_latest(src: dict[str, Any]) -> str | None:
    kind = src["kind"]
    if kind == "github-tag":
        return latest_github_tag(src["repo"])
    if kind == "pypi":
        return latest_pypi(src["package"])
    if kind == "npm":
        return latest_npm(src["package"])
    return None  # vendor-managed / license-only: not tracked upstream


def is_update(pinned: str | None, latest: str | None, kind: str) -> bool:
    if not pinned or not latest:
        return False
    if kind == "github-tag" and is_commit_pin(pinned):
        return False  # a commit cannot be ordered against a tag offline
    a, b = semver_key(pinned), semver_key(latest)
    if a and b:
        return b > a
    return pinned.lstrip("v") != latest.lstrip("v")


def fetch_ref(repo: str, ref: str, dest: Path) -> subprocess.CompletedProcess:
    """Shallow checkout of one tag or commit. `clone --branch` accepts no commit id."""
    url = f"https://github.com/{repo}.git"
    if not is_commit_pin(ref):
        return _git(["clone", "--depth", "1", "--branch", ref, url, str(dest)], timeout=180)
    res = _git(["init", "-q", str(dest)])
    for args in (["fetch", "-q", "--depth", "1", url, ref], ["checkout", "-q", "FETCH_HEAD"]):
        if res.returncode != 0:
            break
        res = _git(["-C", str(dest), *args], timeout=180)
    return res


def compare_trees(local: Path, upstream: Path) -> tuple[list[str], list[str]]:
    """Relative paths whose bytes differ, and paths present on one side only."""
    changed: list[str] = []
    only: list[str] = []

    def walk(cmp: filecmp.dircmp, prefix: str) -> None:
        only.extend(f"local only: {prefix}{n}" for n in sorted(cmp.left_only))
        only.extend(f"upstream only: {prefix}{n}" for n in sorted(cmp.right_only))
        _same, mismatch, errors = filecmp.cmpfiles(cmp.left, cmp.right, cmp.common_files, shallow=False)
        changed.extend(prefix + n for n in sorted([*mismatch, *errors, *cmp.common_funny]))
        for name in sorted(cmp.subdirs):
            walk(cmp.subdirs[name], f"{prefix}{name}/")

    walk(filecmp.dircmp(str(local), str(upstream)), "")
    return changed, only


def cmd_list(sources: list[dict[str, Any]]) -> int:
    for s in sources:
        print(f"{s['id']:<24} {s['kind']:<14} pinned={s.get('pinned') or '-':<10} "
              f"{s.get('repo') or s.get('package') or '(local license only)'}")
    return 0


def cmd_check(sources: list[dict[str, Any]], as_json: bool) -> int:
    rows, stale, failed = [], 0, 0
    for s in sources:
        try:
            latest = resolve_latest(s)
        except Exception as exc:  # network/parse failure -> report, keep going
            rows.append({**s, "latest": None, "update": False, "error": str(exc) or type(exc).__name__})
            failed += 1
            continue
        upd = is_update(s.get("pinned"), latest, s["kind"])
        stale += int(upd)
        rows.append({**s, "latest": latest, "update": upd, "error": None})

    code = 2 if failed else (1 if stale else 0)
    if as_json:
        print(json.dumps(rows, indent=2, default=str))
        return code

    behind = [r for r in rows if r["update"]]
    if behind:
        print(f"UPDATES AVAILABLE ({len(behind)})\n")
        for r in behind:
            print(f"  * {r['title']}")
            print(f"      {r['pinned']}  ->  {r['latest']}   ({r.get('repo') or r.get('package')})")
            print(f"      run: upstream_skill_check.py report {r['id']}")
    if failed:
        print(f"CHECK INCOMPLETE: {failed} lookup(s) failed; see ERROR rows.\n")
    elif not behind:
        print("All tracked upstream sources are current.\n")

    print("Summary")
    for r in rows:
        pin = r.get("pinned") or "-"
        if r["error"]:
            mark = "ERROR"
            detail = r["error"][:60]
        elif r["kind"] in ("vendor-managed", "license-only"):
            mark, detail = "not tracked", "no upstream version source"
        elif r["update"]:
            mark, detail = "BEHIND", f"{pin} -> {r['latest']}"
        elif r["kind"] == "github-tag" and is_commit_pin(pin):
            mark, detail = "commit-pin", f"{pin[:12]} (latest tag {r['latest'] or '-'})"
        else:
            mark, detail = "current", str(pin)
        print(f"  {r['id']:<24} {mark:<12} {detail}")
    return code


def cmd_report(src: dict[str, Any], do_scan: bool) -> int:
    kind = src["kind"]
    if kind in ("vendor-managed", "license-only"):
        print(f"{src['id']}: nothing to compare -- {(src.get('notes') or 'not tracked upstream').strip()}")
        return 0

    tmp = Path(tempfile.mkdtemp(prefix=f"upstream-{src['id']}-"))
    try:
        try:
            latest = resolve_latest(src)
        except Exception as exc:  # network/parse failure is a failed check, not "no update"
            print(f"{src['id']}: lookup failed -- {exc or type(exc).__name__}")
            return 2
        print(f"# {src['title']}\n")
        print(f"* pinned : {src.get('pinned')}")
        print(f"* latest : {latest}")
        print(f"* update : {'yes' if is_update(src.get('pinned'), latest, kind) else 'no'}\n")

        target = tmp
        if kind == "github-tag":
            ref = latest or src.get("pinned")
            if not ref:
                print("  no upstream tag and no pin to fetch")
                return 2
            locals_ = src.get("local_abs_paths") or src.get("local_paths") or []
            subpaths = src.get("report_subpaths") or {}
            if len(locals_) > 1 and not src.get("report_subpath") and set(subpaths) != set(locals_):
                print(f"  {len(locals_)} local paths and no report_subpaths entry for each: one upstream "
                      "tree cannot be diffed against each of them; compare by hand or add report_subpaths")
                return 2
            dest = tmp / "clone"
            print(f"* cloning {src['repo']}@{ref} ...")
            try:
                res = fetch_ref(src["repo"], ref, dest)
            except subprocess.TimeoutExpired:
                print("  clone timed out")
                return 2
            if res.returncode != 0:
                print(f"  clone failed: {res.stderr.strip()}")
                return 2
            if subpaths:
                target = dest
                pairs = [(REPO_ROOT / rel, dest / subpaths[rel]) for rel in locals_]
            else:
                target = dest / src["report_subpath"] if src.get("report_subpath") else dest
                if src.get("local_abs_paths"):
                    local = Path(src["local_abs_paths"][0]).expanduser()
                else:
                    local = REPO_ROOT / src["local_paths"][0]
                if src.get("report_local_subpath"):
                    local = local / src["report_local_subpath"]
                pairs = [(local, target)]
            for local, upstream in pairs:
                if not (local.exists() and upstream.exists()):
                    print(f"* missing: {local if not local.exists() else upstream}")
                    continue
                try:
                    local_label = local.relative_to(REPO_ROOT)
                except ValueError:
                    local_label = local
                print(f"* comparing {local_label} against upstream ...")
                changed, only = compare_trees(local, upstream)
                print(f"* changed files: {len(changed)}")
                for l in changed[:25]:
                    print(f"    - {l}")
                if len(changed) > 25:
                    print(f"    ... and {len(changed) - 25} more")
                if only:
                    print(f"* added/removed paths: {len(only)}")
                    for l in only[:15]:
                        print(f"    - {l}")
        elif kind in ("npm", "pypi"):
            print(f"* {kind} package {src['package']}: latest {latest} "
                  f"(vendored tree at {src['local_paths'][0]})")
            print("  diff not automated for this kind; inspect the package changelog.")

        if do_scan:
            scan_dir = target if target.exists() else tmp
            print(f"\n* SkillSpector scan of {scan_dir.name} (static, --no-llm) ...")
            scanner = skillspector_path()
            if scanner is None:
                print("  skillspector not found; skipping.")
            else:
                try:
                    res = subprocess.run(
                        [str(scanner), "scan", str(scan_dir), "--no-llm",
                         "--format", "json", "--output", str(tmp / "scan.json")],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600,
                    )
                except subprocess.TimeoutExpired:
                    print("  skillspector timed out after 600 s")
                    return 2
                report = tmp / "scan.json"
                if report.exists():
                    data = json.loads(report.read_text(encoding="utf-8"))
                    findings = data if isinstance(data, list) else data.get("findings", [])
                    sev: dict[str, int] = {}
                    for f in findings:
                        sev[str(f.get("severity", "?")).upper()] = sev.get(str(f.get("severity", "?")).upper(), 0) + 1
                    print(f"  findings: {sev or 'none'}")
                    verdict = "REVIEW -- HIGH/CRITICAL present" if any(
                        k in sev for k in ("HIGH", "CRITICAL")) else "no HIGH/CRITICAL"
                    print(f"  verdict : {verdict}")
                else:
                    print(f"  scan produced no report (rc={res.returncode})")
        print("\n* Nothing was downloaded into the estate. Review, then refresh by hand.")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--registry", help="path to an alternate upstream-sources.yaml")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    c = sub.add_parser("check")
    c.add_argument("--json", action="store_true")
    r = sub.add_parser("report")
    r.add_argument("id")
    r.add_argument("--no-scan", action="store_true")
    args = ap.parse_args(argv)

    sources = load_registry(Path(args.registry) if args.registry else REGISTRY)
    if args.cmd == "list":
        return cmd_list(sources)
    if args.cmd == "check":
        return cmd_check(sources, args.json)
    src = next((s for s in sources if s["id"] == args.id), None)
    if not src:
        print(f"unknown source id: {args.id}", file=sys.stderr)
        return 2
    return cmd_report(src, not args.no_scan)


if __name__ == "__main__":
    raise SystemExit(main())
