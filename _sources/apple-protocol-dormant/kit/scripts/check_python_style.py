#!/usr/bin/env python3
from __future__ import annotations
import ast, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SKIP={".git",".venv","venv",".build",".pytest_cache",".mypy_cache",".ruff_cache",".local","node_modules","dist","__pycache__","examples"}
errors=[]; checked=0
for path in sorted(ROOT.rglob("*.py")):
    if any(part in SKIP for part in path.parts): continue
    checked += 1
    text=path.read_text(encoding="utf-8")
    try: ast.parse(text, filename=str(path))
    except SyntaxError as exc: errors.append({"path":str(path.relative_to(ROOT)),"line":exc.lineno,"error":exc.msg})
    for number,line in enumerate(text.splitlines(),1):
        if line.endswith((" ","\t")): errors.append({"path":str(path.relative_to(ROOT)),"line":number,"error":"trailing whitespace"})
print(json.dumps({"status":"PASS" if not errors else "FAIL","checked":checked,"errors":errors},indent=2))
raise SystemExit(1 if errors else 0)
