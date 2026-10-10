#!/usr/bin/env python3
"""Validate KopfSprung structure, Agent Skills metadata, JSON, references, and Python syntax."""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PORTABLE_SKILL=ROOT.parent/'skills'/'study-pack'/'SKILL.md'
NAME_RE=re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')


def _yaml_value(value: str) -> str:
    value=value.strip()
    if len(value)>=2 and value[0]==value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def parse_manifest_yaml(path: Path) -> dict:
    """Parse the small scalar/list/map subset used by our checked-in manifests."""
    data={}; section=None; subsection=None
    for lineno,raw in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
        if not raw.strip() or raw.lstrip().startswith('#'): continue
        indent=len(raw)-len(raw.lstrip(' ')); text=raw.strip()
        if indent==0:
            if ':' not in text: raise ValueError(f'line {lineno}: expected key/value')
            key,value=text.split(':',1); key=key.strip(); value=value.strip()
            if value:
                data[key]=_yaml_value(value); section=None; subsection=None
            else:
                data[key]={} if key=='bindings' else []
                section=key; subsection=None
            continue
        if indent==2 and section=='bindings' and text.endswith(':'):
            key=text[:-1].strip()
            if not key: raise ValueError(f'line {lineno}: empty binding key')
            data['bindings'][key]=[]; subsection=key; continue
        if text.startswith('- '):
            value=_yaml_value(text[2:])
            if indent==2 and isinstance(data.get(section),list):
                data[section].append(value); continue
            if indent==4 and section=='bindings' and subsection:
                data['bindings'][subsection].append(value); continue
        raise ValueError(f'line {lineno}: unsupported manifest structure')
    return data


def package_paths(pattern):
    # Dependencies, derived output and private course originals are not shipped code.
    ignored={'.venv','venv','node_modules','__pycache__','.git','output','.pytest_cache'}
    for path in ROOT.rglob(pattern):
        rel=path.relative_to(ROOT)
        if any(part in ignored for part in rel.parts):
            continue
        if len(rel.parts)>2 and rel.parts[0]=='input' and rel.parts[2]=='sources':
            continue
        yield path


# Retired MCP ids bound by integration/mcp-bindings.yaml, recorded beside the
# package now that it ships inside the Learning app. LEARNING_PROTOCOL_MCP_POLICY
# may point at the agents repository's integrations/mcp/retired.json instead.
ESTATE_MCP_POLICY=Path(os.environ.get('LEARNING_PROTOCOL_MCP_POLICY') or ROOT/'integration'/'retired-mcp.json')


def retired_mcp_ids() -> set[str]:
    """MCP server ids the shared agents repository records as retired source.

    The Learning Protocol keeps its historical domain-to-MCP declarations while the
    owning repository records those servers as retired (its
    `integrations/mcp/retired.json`, mirrored for the bound ids in
    `integration/retired-mcp.json`). A missing or malformed policy yields an empty
    set, which preserves the strict unknown-server error.
    """
    try: data=json.loads(ESTATE_MCP_POLICY.read_text(encoding='utf-8'))
    except Exception: return set()
    ids=data.get('source_packages') if isinstance(data,dict) else None
    if not isinstance(ids,list): return set()
    return {i for i in ids if isinstance(i,str) and i}


def mcp_root_issues(servers_root: Path, bound_ids: set[str], retired: set[str]) -> tuple[list[str], list[str]]:
    """Classify an absent shared MCP root against the estate retirement policy.

    A missing root is tolerated only when every declared server is recorded as
    retired; any unrecorded server stays a hard error so a real re-registration or
    typo cannot pass silently. A present root keeps the original strict check.
    """
    if servers_root.is_dir(): return [], []
    unresolved=sorted(i for i in bound_ids if i not in retired)
    if unresolved:
        return ([f'integration/mcp-bindings.yaml: MCP root does not exist: {servers_root} '
                 f'(unresolved servers: {", ".join(unresolved)})'], [])
    return ([], [f'integration/mcp-bindings.yaml: MCP root {servers_root} is absent; all '
                 f'{len(bound_ids)} declared server(s) are recorded as retired in the shared estate policy'])


def validate_domain_and_mcp_manifests(errors: list[str], warnings: list[str], skill_names: set[str], workflow_names: set[str]) -> None:
    """Validate domain routing metadata against local skills, workflows, and shared MCPs."""
    domains_root=ROOT/'domains'
    paths=sorted(domains_root.glob('*/manifest.yaml'))
    if not paths:
        errors.append('no domain manifests found'); return
    domain_data={}
    for path in paths:
        try: data=parse_manifest_yaml(path)
        except Exception as exc:
            errors.append(f'{path.relative_to(ROOT)}: invalid manifest: {exc}'); continue
        directory=path.parent.name; domain_id=data.get('id')
        if domain_id!=directory:
            errors.append(f'{path.relative_to(ROOT)}: id {domain_id!r} does not match directory {directory!r}')
        required=('id','display_name','kind','skills','agents','workflows','mcps')
        for key in required:
            if key not in data: errors.append(f'{path.relative_to(ROOT)}: missing {key}')
        domain_data[directory]=data
        inherits=data.get('inherits')
        if inherits and not (path.parent/inherits).resolve().is_file():
            errors.append(f'{path.relative_to(ROOT)}: missing inherited manifest {inherits}')
        for key in ('skills','agents','workflows','mcps'):
            values=data.get(key,[])
            if not isinstance(values,list):
                errors.append(f'{path.relative_to(ROOT)}: {key} must be a list'); continue
            if len(values)!=len(set(values)):
                errors.append(f'{path.relative_to(ROOT)}: duplicate {key} entry')
            if key=='skills':
                for value in values:
                    if value not in skill_names: errors.append(f'{path.relative_to(ROOT)}: unknown skill {value}')
            elif key=='agents':
                for value in values:
                    if not (ROOT/'agents'/f'{value}.md').is_file(): errors.append(f'{path.relative_to(ROOT)}: missing agent {value}')
            elif key=='workflows':
                for value in values:
                    if value not in workflow_names: errors.append(f'{path.relative_to(ROOT)}: missing workflow {value}')

    bindings_path=ROOT/'integration'/'mcp-bindings.yaml'
    if not bindings_path.is_file():
        errors.append('missing integration/mcp-bindings.yaml'); return
    try: bindings_data=parse_manifest_yaml(bindings_path)
    except Exception as exc:
        errors.append(f'integration/mcp-bindings.yaml: invalid manifest: {exc}'); return
    bindings=bindings_data.get('bindings')
    if not isinstance(bindings,dict):
        errors.append('integration/mcp-bindings.yaml: bindings must be a map'); return
    if set(bindings)!=set(domain_data):
        errors.append('integration/mcp-bindings.yaml: binding domains must match domain manifests '
                      f'({sorted(set(domain_data)-set(bindings))} missing, {sorted(set(bindings)-set(domain_data))} extra)')
    servers_root_value=bindings_data.get('servers_root')
    if not servers_root_value:
        errors.append('integration/mcp-bindings.yaml: missing servers_root'); return
    servers_root=(bindings_path.parent/servers_root_value).resolve()
    retired=retired_mcp_ids()
    root_present=servers_root.is_dir()
    bound_ids={mcp_id for mcp_ids in bindings.values() for mcp_id in mcp_ids}
    root_errors,root_warnings=mcp_root_issues(servers_root,bound_ids,retired)
    errors.extend(root_errors); warnings.extend(root_warnings)
    for domain_id,data in domain_data.items():
        declared=set(data.get('mcps',[])); bound=set(bindings.get(domain_id,[]))
        if declared!=bound:
            errors.append(f'{domains_root/domain_id}/manifest.yaml: MCP list differs from integration/mcp-bindings.yaml')
        if not root_present:
            continue
        for mcp_id in sorted(bound):
            if not (servers_root/mcp_id).is_dir():
                errors.append(f'integration/mcp-bindings.yaml: unknown MCP server {mcp_id!r} for {domain_id}')


def frontmatter(path: Path):
    text=path.read_text(encoding='utf-8')
    if not text.startswith('---\n'): return None,'missing opening frontmatter delimiter'
    end=text.find('\n---\n',4)
    if end<0: return None,'missing closing frontmatter delimiter'
    raw=text[4:end]; data={}; current=None
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith('#'): continue
        if line.startswith(' ') or line.startswith('\t'): continue
        if ':' not in line: continue
        k,v=line.split(':',1); v=v.strip()
        if v.startswith('"'):
            try: v=json.loads(v)
            except Exception: pass
        data[k.strip()]=v
    return data,None


def main() -> int:
    errors=[]; warnings=[]
    required=['README.md','QUICKSTART.md','ARCHITECTURE.md','PIPELINE.md','LICENSE','VERSION','aion.py','cli.py','coursepack_cli.py','agents.md','CLAUDE.md','agents/assistant-manifest.json','workflows/README.md','workspace-template/configuration.json','tools/course_intake.py','tools/schemas/study_package.schema.json','schemas/course-manifest.schema.json']
    for rel in required:
        if not (ROOT/rel).exists(): errors.append(f'missing required file: {rel}')
    skill_paths=sorted((ROOT/'skills').glob('*/SKILL.md'))
    if not skill_paths: errors.append('no skills found')
    names=set()
    for path in skill_paths:
        data,err=frontmatter(path)
        if err: errors.append(f'{path.relative_to(ROOT)}: {err}'); continue
        name=data.get('name',''); desc=data.get('description','')
        if not NAME_RE.fullmatch(name): errors.append(f'{path.relative_to(ROOT)}: invalid name {name!r}')
        if name!=path.parent.name: errors.append(f'{path.relative_to(ROOT)}: name does not match folder')
        if name in names: errors.append(f'duplicate skill name: {name}')
        names.add(name)
        if not desc or len(desc)>1024: errors.append(f'{path.relative_to(ROOT)}: description length invalid ({len(desc)})')
        lines=path.read_text(encoding='utf-8').splitlines()
        if len(lines)>500: warnings.append(f'{path.relative_to(ROOT)}: {len(lines)} lines exceeds recommended 500')
        for ref in re.findall(r'`(references/[A-Za-z0-9_.\-/]+)`',path.read_text(encoding='utf-8')):
            if not (path.parent/ref).exists(): errors.append(f'{path.relative_to(ROOT)}: missing referenced file {ref}')
    try:
        manifest=json.loads((ROOT/'agents/assistant-manifest.json').read_text(encoding='utf-8'))
        for a in manifest.get('assistants',[]):
            rf=ROOT/a.get('rules_file','')
            if not rf.exists(): errors.append(f'assistant {a.get("id")}: missing rules file {a.get("rules_file")}')
            for s in a.get('skills',[]):
                if s not in names: errors.append(f'assistant {a.get("id")}: unknown skill {s}')
    except Exception as exc: errors.append(f'assistant manifest invalid: {exc}')
    for path in package_paths('*.json'):
        try: json.loads(path.read_text(encoding='utf-8'))
        except Exception as exc: errors.append(f'invalid JSON {path.relative_to(ROOT)}: {exc}')
    for path in package_paths('*.py'):
        try: ast.parse(path.read_text(encoding='utf-8'),filename=str(path))
        except SyntaxError as exc: errors.append(f'Python syntax error {path.relative_to(ROOT)}:{exc.lineno}: {exc.msg}')
    workflow_files=list((ROOT/'workflows').glob('W*.md'))
    if len(workflow_files)<30: errors.append(f'expected >=20 workflows; found {len(workflow_files)}')
    validate_domain_and_mcp_manifests(errors,warnings,names,{path.stem for path in workflow_files})
    # Integrated course compiler checks.
    course_projects=sorted((ROOT/'input').glob('*/COURSE_PROJECT.md')) if (ROOT/'input').exists() else []
    content_contracts=sorted((ROOT/'input').glob('*/study_package.json')) if (ROOT/'input').exists() else []
    if not course_projects: errors.append('no example COURSE_PROJECT.md files found')
    if not content_contracts: errors.append('no example study_package.json contracts found')
    if not PORTABLE_SKILL.is_file():
        errors.append('missing shared portable study-pack skill: ../skills/study-pack/SKILL.md')
    if not (ROOT/'.claude/commands/goal.md').is_file(): errors.append('missing Claude course-pack orchestration command')
    manifest_path=ROOT/'manifest.json'
    if manifest_path.exists():
        try:
            release_manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
            version=(ROOT/'VERSION').read_text(encoding='utf-8').strip()
            if release_manifest.get('version')!=version:
                errors.append(f'manifest version {release_manifest.get("version")!r} does not match VERSION {version!r}')
            comp=release_manifest.get('components',{})
            actual={'assistants':len(manifest.get('assistants',[])),'skills':len(skill_paths),'workflows':len(workflow_files),'schemas':len(list((ROOT/'schemas').glob('*.json'))),'benchmark_cases':sum(1 for line in (ROOT/'benchmarks/cases.jsonl').read_text(encoding='utf-8').splitlines() if line.strip())}
            for key,value in actual.items():
                if key in comp and comp.get(key)!=value: errors.append(f'manifest component count mismatch for {key}: {comp.get(key)} != {value}')
        except Exception as exc: errors.append(f'release manifest invalid: {exc}')
    checksums_path=ROOT/'CHECKSUMS.sha256'
    if checksums_path.exists():
        for lineno,line in enumerate(checksums_path.read_text(encoding='utf-8').splitlines(),1):
            if not line.strip(): continue
            try: expected,rel=line.split('  ',1)
            except ValueError: errors.append(f'CHECKSUMS.sha256 line {lineno}: malformed'); continue
            target=ROOT/rel
            if not target.is_file(): errors.append(f'CHECKSUMS.sha256 line {lineno}: missing {rel}'); continue
            h=hashlib.sha256(target.read_bytes()).hexdigest()
            if h!=expected: errors.append(f'checksum mismatch: {rel}')
    text_suffixes = {'.md', '.txt', '.py', '.json', '.yaml', '.yml', '.toml', '.sh', '.ps1', ''}
    for path in package_paths('*'):
        if (not path.is_file() or path == Path(__file__).resolve() or
                '__pycache__' in path.parts or path.suffix not in text_suffixes):
            continue
        text = path.read_text(encoding='utf-8', errors='ignore')
        personal_patterns = (
            '/mnt/data/', '/Users/luis', '/home/luis', 'D:/Users/luis', 'D:\\Users\\luis',
        )
        if any(token in text for token in personal_patterns):
            errors.append(f'personal or container-specific path leaked into package: {path.relative_to(ROOT)}')
    print(f'Package: {ROOT}')
    print(f'Skills: {len(skill_paths)}; workflows: {len(workflow_files)}; JSON files: {len(list(package_paths("*.json")))}; Python files: {len(list(package_paths("*.py")))}')
    for w in warnings: print('WARNING:',w)
    for e in errors: print('ERROR:',e)
    if errors: print(f'FAILED with {len(errors)} error(s).'); return 1
    print('PASS: package structure and static checks are valid.'); return 0

if __name__=='__main__': raise SystemExit(main())
