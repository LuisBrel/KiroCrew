#!/usr/bin/env python3
from __future__ import annotations
import json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SKIP_PARTS={".venv","venv",".ruff_cache","Atlas.xcodeproj",".local","FieldBrief.xcodeproj",".git",".build","dist","node_modules","__pycache__"}
ALLOW={".env.example","docker-compose.yml","docker-compose.faults.yml","source-index.yaml","scan_secrets.py"}
PATTERNS={
 "private_key":re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
 "aws_access_key":re.compile(r"AKIA[0-9A-Z]{16}"),
 "github_token":re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
 "openai_key":re.compile(r"(?:^|[^A-Za-z0-9_-])sk-(?:proj-)?[A-Za-z0-9]{20,}(?:$|[^A-Za-z0-9_-])"),
 "generic_bearer":re.compile(r"Bearer\s+[A-Za-z0-9._~-]{24,}"),
}
findings=[]
for path in ROOT.rglob("*"):
    if not path.is_file() or any(part in SKIP_PARTS for part in path.parts) or path.name in ALLOW: continue
    if path.stat().st_size > 2_000_000: continue
    try: text=path.read_text(encoding="utf-8")
    except UnicodeDecodeError: continue
    for name,pat in PATTERNS.items():
        for m in pat.finditer(text): findings.append({"path":path.relative_to(ROOT).as_posix(),"line":text.count("\n",0,m.start())+1,"rule":name})
report={"status":"PASS" if not findings else "FAIL","findings":findings,"scanned_root":str(ROOT)}
(ROOT/"docs/reports/SECURITY_VALIDATION_REPORT.json").parent.mkdir(parents=True,exist_ok=True)
(ROOT/"docs/reports/SECURITY_VALIDATION_REPORT.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps(report,indent=2))
raise SystemExit(1 if findings else 0)
