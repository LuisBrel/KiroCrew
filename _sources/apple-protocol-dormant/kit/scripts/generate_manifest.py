#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import os
from pathlib import Path

SKIP_PARTS = {
    ".git",
    ".build",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".apple-agents",
    "runtime",
}


def records(root: Path, output: Path):
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix().casefold()):
        if not path.is_file() or path.is_symlink() or path.resolve() == output.resolve():
            continue
        relative = path.relative_to(root)
        if any(part in SKIP_PARTS for part in relative.parts):
            continue
        data = path.read_bytes()
        rel = relative.as_posix()
        yield {
            "path": rel,
            "packages": ["source-repository"],
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "content_type": mimetypes.guess_type(path.name)[0] or "application/octet-stream",
            "classification": "generated"
            if rel.startswith(("docs/reports/", "dist-manifest/", "git-bundles/"))
            else "source",
            "executable": bool(path.stat().st_mode & 0o111),
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    output = (args.output or root / "dist-manifest/REPOSITORY_MANIFEST.json").resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    items = list(records(root, output))
    payload = {"name": "Apple-Agent-System", "version": "1.0.0", "files": items}
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "files": len(items), "output": str(output)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
