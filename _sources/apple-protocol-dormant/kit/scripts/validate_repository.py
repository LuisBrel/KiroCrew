#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, os, re, subprocess, sys, tomllib
from collections import Counter
from pathlib import Path
import yaml
from apple_agents_core.schema_validation import local_validator
ROOT=Path(__file__).resolve().parents[1]
SKIP={".venv","venv",".ruff_cache","Atlas.xcodeproj",".git",".build","node_modules","dist","__pycache__",".pytest_cache",".local","FieldBrief.xcodeproj"}

def main() -> int:
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,default=ROOT); a=ap.parse_args(); root=a.root.resolve()
    checks=[]
    def check(name, ok, detail=""):
        checks.append({"name":name,"status":"PASS" if ok else "FAIL","detail":str(detail)})
    required=["README.md","START_HERE.md","AGENTS.md","CUSTOMIZE.yaml","pyproject.toml","package.json","Makefile","apps/control-plane-api","apps/observability-dashboard","apps/golden-reference-product","packages/apple-agents-core","packages/secure-mcp-gateway","packages/AppleProductCore","packages/AppleProductUI","packages/reference-backend","agent-system/personas","agent-system/skills","schemas","docs/adr"]
    missing=[p for p in required if not (root/p).exists()]; check("required paths",not missing,missing)
    personas=list((root/"agent-system/personas").glob("*.md")); skills=list((root/"agent-system/skills").glob("*/SKILL.md")); adrs=list((root/"docs/adr").glob("*.md")); evals=list((root/"packages/agent-eval-lab/evals/cases").glob("*/*/case.json")); runbooks=list((root/"backend-platform/incident-response").glob("*.md"))
    check("catalog and operational surfaces present",bool(personas) and bool(skills) and bool(adrs) and bool(evals) and bool(runbooks),{"personas":len(personas),"skills":len(skills),"adrs":len(adrs),"evals":len(evals),"runbooks":len(runbooks)})
    active_skills={entry["name"]:entry for entry in yaml.safe_load((root/"agent-system/registries/skills-index.yaml").read_text())["skills"] if entry.get("discovery")=="entry"}
    unsafe=[]; paths=[]; empty=[]
    for p in root.rglob("*"):
        rel=p.relative_to(root)
        if any(part in SKIP for part in rel.parts): continue
        if p.is_symlink():
            entry = active_skills.get(p.name)
            expected = (root/entry["path"]).parent if entry else None
            approved = expected is not None and rel.parts[:2] == (".agents", "skills") and len(rel.parts) == 3 and p.resolve().is_relative_to(root) and p.resolve() == expected.resolve() and (expected/"SKILL.md").is_file()
            if not approved: unsafe.append(rel.as_posix())
        if p.is_file():
            paths.append(rel.as_posix())
            if p.stat().st_size==0: empty.append(rel.as_posix())
    check("no unsafe symlinks",not unsafe,unsafe); check("no empty files",not empty,empty)
    folded=Counter(os.path.normcase(x).casefold() for x in paths); collisions=[k for k,v in folded.items() if v>1]; check("no case-fold collisions",not collisions,collisions)
    parse_errors=[]
    for p in root.rglob("*"):
        if not p.is_file() or any(part in SKIP for part in p.relative_to(root).parts): continue
        try:
            if p.suffix==".json" or p.name.endswith(".xcprivacy"): json.loads(p.read_text()) if p.suffix==".json" else None
            elif p.suffix in {".yaml",".yml"}: yaml.safe_load(p.read_text())
            elif p.suffix==".toml": tomllib.loads(p.read_text())
        except Exception as exc: parse_errors.append({"path":p.relative_to(root).as_posix(),"error":str(exc)[:200]})
    check("structured files parse",not parse_errors,parse_errors[:20])
    schema_errors=[]
    for example in (root/"fixtures/schema-examples").glob("*.json"):
        schema=root/"schemas"/(example.stem+".schema.json")
        if schema.is_file():
            try:
                instance=json.loads(example.read_text())
                local_validator(schema, root).validate(instance)
            except Exception as exc: schema_errors.append({"example":example.name,"error":str(exc)[:200]})
    check("schema examples validate",not schema_errors,schema_errors)
    command_text=(root/"Makefile").read_text(); commands=["bootstrap","doctor","lint","typecheck","test","test-integration","evals","demo","dashboard","backend-up","backend-test","apple-test","security","validate","package","clean"]
    missing_cmd=[c for c in commands if not re.search(rf"(?m)^{re.escape(c)}:",command_text)]; check("required root commands",not missing_cmd,missing_cmd)
    source=yaml.safe_load((root/"docs/sources/source-index.yaml").read_text()); bad_sources=[s.get("id") for s in source.get("sources",[]) if not all(s.get(k) for k in ("title","url","accessed","areas","recheck_days"))]
    check("source provenance",not bad_sources,bad_sources)
    catalog = subprocess.run([sys.executable,str(root/"scripts/generate_catalog.py"),"--check"],capture_output=True,text=True)
    check("canonical catalog adapters",catalog.returncode == 0,catalog.stdout.strip() or catalog.stderr[-1000:])
    result={"status":"PASS" if all(c["status"]=="PASS" for c in checks) else "FAIL","checks":checks}
    report_dir=root/"docs/reports"; report_dir.mkdir(parents=True,exist_ok=True)
    (report_dir/"REPOSITORY_VALIDATION_REPORT.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    lines=["# Repository Validation Report","",f"Overall: **{result['status']}**","","| Check | Status | Detail |","|---|---|---|"]+[f"| {c['name']} | {c['status']} | {str(c['detail']).replace('|','/')[:180]} |" for c in checks]
    (report_dir/"REPOSITORY_VALIDATION_REPORT.md").write_text("\n".join(lines)+"\n")
    print(json.dumps(result,indent=2)); return 0 if result["status"]=="PASS" else 1
if __name__=="__main__": raise SystemExit(main())
