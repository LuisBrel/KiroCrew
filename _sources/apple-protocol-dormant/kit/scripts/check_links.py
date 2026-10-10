#!/usr/bin/env python3
from __future__ import annotations
import json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
missing=[]; checked=0
pattern=re.compile(r"\[[^\]]+\]\((?!https?://|mailto:|#)([^)]+)\)")
for path in ROOT.rglob("*.md"):
    if any(part in {".venv","venv",".ruff_cache","Atlas.xcodeproj",".local","FieldBrief.xcodeproj",".git",".build","dist","node_modules"} for part in path.parts): continue
    text=path.read_text(encoding="utf-8",errors="replace")
    for target in pattern.findall(text):
        clean=target.split("#",1)[0]
        if not clean or clean.startswith("sandbox:"): continue
        checked+=1
        if not (path.parent/clean).resolve().exists(): missing.append({"source":path.relative_to(ROOT).as_posix(),"target":target})
print(json.dumps({"status":"PASS" if not missing else "FAIL","checked":checked,"missing":missing[:100]},indent=2))
raise SystemExit(1 if missing else 0)
