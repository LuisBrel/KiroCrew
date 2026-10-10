#!/usr/bin/env python3
"""Validate canonical skill/requirement coverage, config syntax and local links. Not an app readiness check."""
from __future__ import annotations
import hashlib,json,re,plistlib,tomllib
from pathlib import Path
from kitlib import KIT_ROOT,load,within
from generate_catalog import views
EXPECTED={f'G{i:03}' for i in range(1,91)}
def validate(root=KIT_ROOT):
    errors=[];counts={'skills':0,'gates':0,'sources':0,'markdown_links':0,'files':0}
    try:import yaml
    except ImportError:return ['Install reviewed requirements-checks.txt in a venv for YAML validation'],counts
    try:
        skills=load(root/'.agents/registry.json')['skills'];sources=load(root/'research/sources.json')['sources'];gates=load(root/'compliance/release-gates.json')['gates']
        counts.update(skills=len(skills),gates=len(gates),sources=len(sources))
        sn={s['name']:s for s in skills};src={s['id']:s for s in sources};gm={g['id']:g for g in gates}
        if len(sn)!=len(skills):errors.append('Duplicate skill names')
        if len(src)!=len(sources):errors.append('Duplicate source IDs')
        if set(gm)!=EXPECTED or len(gates)!=len(EXPECTED):errors.append('Missing/duplicate/unknown canonical gate')
        for s in skills:
            p=within(root,s['path'],must_exist=False)
            if not p.is_file():errors.append('Missing skill '+s['name']);continue
            text=p.read_text(encoding='utf-8')
            if not text.startswith('---\n'):errors.append('Missing frontmatter '+s['name']);continue
            fm=yaml.safe_load(text.split('---',2)[1])
            if fm.get('name')!=s['name'] or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',fm.get('name','')) or len(s['name'])>64 or not fm.get('description'):errors.append('Invalid skill metadata '+s['name'])
            if not (root/s['workflow']).is_file():errors.append('Missing workflow '+s['name'])
            if set(s['gate_ids'])-set(gm):errors.append('Skill has unknown gates '+s['name'])
            if set(s['source_ids'])-set(src):errors.append('Skill has unknown sources '+s['name'])
            if set(s.get('companion_skills',[]))-set(sn):errors.append('Unknown companion skill '+s['name'])
            expected={g['id'] for g in gates if s['name']==g['primary_skill'] or s['name'] in g['supporting_skills']}
            if set(s['gate_ids'])!=expected:errors.append('Drifted gate routing '+s['name'])
        for g in gates:
            if g['primary_skill'] not in sn or any(s not in sn for s in g['supporting_skills']):errors.append('Missing gate skill '+g['id'])
            if not g['source_ids'] or set(g['source_ids'])-set(src):errors.append('Missing source reference '+g['id'])
            if g['requirement_type'] not in {'apple_requirement','apple_conditional','project_policy'}:errors.append('Unclassified rule '+g['id'])
            for k in ['acceptance','applicability_rule','evidence_kind']:
                if not g.get(k):errors.append('Missing '+k+' '+g['id'])
        groups=load(root/'compliance/user-requirements.json')['groups']
        if len(groups)!=7:errors.append('Missing user requirement group')
        for g in groups:
            if set(g['gate_ids'])-set(gm) or g['primary_skill'] not in sn or set(g['source_ids'])-set(src):errors.append('Invalid user requirement mapping '+g['name'])
        for rel,generated in views(root).items():
            p=root/rel
            if not p.exists() or p.read_text(encoding='utf-8')!=generated:errors.append('Stale generated view '+rel)
        for p in root.rglob('*'):
            if not p.is_file() or any(x in {'.local','.build','.git','__pycache__','.venv'} for x in p.relative_to(root).parts):continue
            counts['files']+=1
            # Evidence may be streaming into a file while this check runs. Its contents are
            # validated by release_preflight, not treated as authoritative configuration.
            if p.suffix in {'.p8','.p12','.mobileprovision','.ttf','.otf','.woff','.woff2'}:errors.append('Forbidden credential/font artifact '+str(p.relative_to(root)))
            if 'evidence' in p.relative_to(root).parts:continue
            if p.suffix=='.json':json.loads(p.read_text(encoding='utf-8'))
            elif p.suffix=='.toml':tomllib.loads(p.read_text(encoding='utf-8'))
            elif p.suffix in {'.yml','.yaml'}:yaml.safe_load(p.read_text(encoding='utf-8'))
            elif p.suffix in {'.plist','.xcprivacy','.entitlements'}:plistlib.loads(p.read_bytes())
            if p.suffix=='.md':
                text=re.sub(r'```.*?```','',p.read_text(encoding='utf-8'),flags=re.S)
                for link in re.findall(r'\[[^\]]+\]\(([^\s)]+)\)',text):
                    if link.startswith(('https://','http://','mailto:','#')):continue
                    path=link.split('#',1)[0];dest=(p.parent/path).resolve()
                    if not dest.is_relative_to(root.resolve()) or not dest.exists():errors.append('Broken/escaping link '+str(p.relative_to(root))+': '+link)
                    counts['markdown_links']+=1
        from native_contract import validate as validate_native
        errors.extend(validate_native(root))
        from frontend_contract import validate as validate_frontend
        errors.extend(validate_frontend(root))
        if len((root/'AGENTS.md').read_bytes())>10_000:errors.append('Core AGENTS.md exceeds kit context budget')
        cfg=yaml.safe_load((root/'.xcodebuildmcp/config.yaml').read_text(encoding='utf-8'))
        if cfg.get('schemaVersion')!=1 or cfg.get('sentryDisabled') is not True or cfg.get('enabledWorkflows')!=['simulator']:errors.append('Default MCP profile drifted from reviewed minimum')
        lock=load(root/'config/toolchain-lock.json')
        for key,entry in lock.items():
            if isinstance(entry,dict):
                for sid in entry.get('source_ids',entry.get('sources',[]))+([entry['source_id']] if entry.get('source_id') else []):
                    if sid not in src:errors.append('Unknown toolchain source '+sid)
        if lock['xcodebuildmcp']['version']!='2.7.0':errors.append('Tool pin changed; update reviewed validator/lock together')
        profile=hashlib.sha256((root/'.xcodebuildmcp/config.yaml').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        if lock['xcodebuildmcp'].get('project_config_sha256')!=profile:errors.append('Reviewed MCP profile and its lock pin differ; review both together')
    except (OSError,ValueError,KeyError,TypeError,yaml.YAMLError,plistlib.InvalidFileException) as e:errors.append(type(e).__name__+': '+str(e))
    return errors,counts
if __name__=='__main__':
    e,c=validate();print(json.dumps({'kit_structure':'FAIL' if e else 'PASS','counts':c,'errors':e,'app_release_ready':False},indent=2));raise SystemExit(1 if e else 0)
