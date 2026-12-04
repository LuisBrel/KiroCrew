"""Repoint Ego Lite's agent-discovery links to the guarded Personal Crew router.

Dry-run by default. `--apply` changes only existing symlinks, preserves every
original link in a timestamped backup folder, refuses real directories, and writes
a manifest describing the original targets. It never edits a vendor skill copy.

Usage:
  python3 tools/repair_discovery_links.py [--apply] [--json] [--target PATH]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from preflight_ego_browser import OTHER_COPY_DIRS, ROUTER_MARKER, router_problem  # noqa: E402

DEFAULT_TARGET = Path.home() / ".kiro" / "crew" / "apps" / "personal-crew" / "vendor-skills" / "ego-browser"


def discovery_links(dirs=None) -> list[Path]:
    """Every discovery entry Ego Lite may have created, whether it currently exists or not."""
    return [Path(base).expanduser() / "ego-browser"
            for base in (OTHER_COPY_DIRS if dirs is None else dirs)]


def inspect(links: list[Path], target: Path) -> list[dict]:
    """Plan exact repairs without changing anything."""
    target = target.expanduser().resolve()
    problem = router_problem(target)
    if problem:
        raise ValueError(f"target is not a usable Personal Crew router: {problem}")
    records = []
    for link in links:
        link = link.expanduser()
        if not (link.exists() or link.is_symlink()):
            continue
        record = {"path": str(link), "action": "skip", "original": None, "target": str(target)}
        if not link.is_symlink():
            record.update(action="refuse", detail="a real directory or file occupies the discovery path")
        else:
            original = os.readlink(link)
            record["original"] = original
            try:
                resolved = link.resolve()
                text = (resolved / "SKILL.md").read_text(encoding="utf-8", errors="replace")
            except OSError:
                resolved = None
                text = ""
            if resolved == target or (link.is_symlink() and ROUTER_MARKER in text):
                record["detail"] = "already points to a managed Personal Crew router"
            else:
                record.update(action="repoint", detail="currently points away from the managed router")
        records.append(record)
    return records


def apply_repairs(records: list[dict], *, backup_root: Path, now: datetime | None = None) -> dict:
    """Apply a fully validated plan and retain the original links and a manifest."""
    refused = [record for record in records if record["action"] == "refuse"]
    if refused:
        return {"ok": False, "changed": 0, "backup": None,
                "error": "refusing before any change because a discovery path is not a symlink",
                "records": refused}

    changes = [record for record in records if record["action"] == "repoint"]
    if not changes:
        return {"ok": True, "changed": 0, "backup": None, "records": records}

    # A different installer or agent may have changed a link after inspection.
    # Refuse the entire stale plan before creating a backup or replacing links.
    for record in changes:
        link = Path(record["path"])
        try:
            unchanged = link.is_symlink() and os.readlink(link) == record["original"]
        except OSError:
            unchanged = False
        if not unchanged:
            return {"ok": False, "changed": 0, "backup": None,
                    "error": f"discovery path changed since inspection: {link}", "records": records}

    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    backup = backup_root.expanduser() / f"ego-browser-links-{stamp}"
    backup.mkdir(parents=True, exist_ok=False)
    backed_up = []
    for index, record in enumerate(changes, 1):
        link = Path(record["path"])
        original = record["original"]
        saved = backup / f"{index:02d}-{link.parent.name}-ego-browser.link"
        os.symlink(original, saved, target_is_directory=True)
        link.unlink()
        link.symlink_to(record["target"], target_is_directory=True)
        backed_up.append({"path": str(link), "original": original, "backup": str(saved)})

    manifest = {
        "created_at": (now or datetime.now(timezone.utc)).isoformat(),
        "changes": backed_up,
    }
    (backup / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {"ok": True, "changed": len(changes), "backup": str(backup),
            "records": records}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--apply", action="store_true", help="apply changes; otherwise print the plan")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET,
                        help=f"managed router folder (default: {DEFAULT_TARGET})")
    parser.add_argument("--dirs", action="append", default=None,
                        help="override a discovery base directory (repeatable; testing/admin use)")
    args = parser.parse_args(argv)
    try:
        records = inspect(discovery_links(args.dirs), args.target)
    except (OSError, ValueError) as exc:
        print(f"repair_discovery_links: refused: {exc}", file=sys.stderr)
        return 2
    if args.apply:
        result = apply_repairs(
            records,
            backup_root=Path.home() / "Library" / "Application Support" / "ChatWorkspaceSafety" / "backups",
        )
    else:
        result = {
            "ok": not any(record["action"] == "refuse" for record in records),
            "changed": 0,
            "backup": None,
            "records": records,
            "dry_run": True,
        }
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        for record in result["records"]:
            print(f"{record['action']:7} {record['path']} -> {record['target']} ({record['detail']})")
        if result.get("backup"):
            print(f"backup: {result['backup']}")
        if result.get("dry_run"):
            print("DRY RUN: no links changed; rerun with --apply after reviewing the plan")
        if result.get("error"):
            print(result["error"], file=sys.stderr)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
