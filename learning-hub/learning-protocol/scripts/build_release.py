#!/usr/bin/env python3
"""Generate manifest/checksums and build an KopfSprung release ZIP."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path

from _common import sha256_file, utc_now

EXCLUDE_NAMES={'CHECKSUMS.sha256','manifest.json'}
EXCLUDE_PARTS={'__pycache__','.git','.pytest_cache','.venv','venv'}
EXCLUDE_TOP_LEVEL={'output'}
EXCLUDE_SUFFIXES={'.pyc','.pyo','.zip'}
FIXED_ZIP_TIME=(2026,8,2,0,0,0)


def included_files(root:Path):
    for p in sorted(x for x in root.rglob('*') if x.is_file()):
        rel=p.relative_to(root)
        if any(part in EXCLUDE_PARTS for part in rel.parts) or (rel.parts and rel.parts[0] in EXCLUDE_TOP_LEVEL): continue
        if p.name in EXCLUDE_NAMES or p.suffix.lower() in EXCLUDE_SUFFIXES: continue
        yield p,rel


def count_components(root:Path):
    return {
        'assistants':len(json.loads((root/'agents/assistant-manifest.json').read_text(encoding='utf-8')).get('assistants',[])),
        'skills':len(list((root/'skills').glob('*/SKILL.md'))),
        'workflows':len(list((root/'workflows').glob('W*.md'))),
        'schemas':len(list((root/'schemas').glob('*.json'))),
        'scripts':len(list((root/'scripts').glob('*.py')))+len(list((root/'scripts').glob('*.sh')))+len(list((root/'scripts').glob('*.ps1'))),
        'benchmark_cases':sum(1 for line in (root/'benchmarks/cases.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()),
        'unit_tests':sum(1 for path in (root/'tests').glob('test_*.py') for line in path.read_text(encoding='utf-8').splitlines() if line.lstrip().startswith('def test_')),
        'course_content_contracts':len(list((root/'input').glob('*/study_package.json'))),
        'compiler_tools':len(list((root/'tools').glob('*.py'))),
        'iu_core_topic_maps':len(list((root/'examples/iu-applied-ai/tracks').glob('*/topic-map.md'))),
    }


def main()->int:
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',help='ZIP output path; default is package parent/kopfsprung-v<VERSION>.zip')
    ap.add_argument('--skip-smoke',action='store_true',help='Skip validation/tests/benchmark run')
    args=ap.parse_args(); root=Path(__file__).resolve().parents[1]
    for generated in [root/'manifest.json', root/'CHECKSUMS.sha256']:
        if generated.exists(): generated.unlink()
    for d in list(root.rglob('__pycache__')):
        if d.is_dir(): shutil.rmtree(d)
    for p in root.rglob('*.pyc'):
        p.unlink()
    if not args.skip_smoke:
        rc=subprocess.run([sys.executable,'scripts/smoke_test.py'],cwd=root).returncode
        if rc: return rc
    version=(root/'VERSION').read_text(encoding='utf-8').strip()
    files=[]; suffixes=Counter()
    for p,rel in included_files(root):
        files.append({'path':str(rel).replace(os.sep,'/'),'size':p.stat().st_size,'sha256':sha256_file(p)})
        suffixes[p.suffix.lower() or '<none>']+=1
    manifest={
        'schema_version':'1.0','package':'kopfsprung','version':version,
        'generated_at':utc_now(),'components':count_components(root),
        'inventory_summary':{'files_excluding_manifest_and_checksums':len(files),'bytes':sum(x['size'] for x in files),'extensions':dict(sorted(suffixes.items()))},
        'upstream_integrations':{'book-to-skill':{'repository':'https://github.com/virgiliojr94/book-to-skill','bundled':False,'install':'external, at a reviewed upstream tag'}},
        'files':files,
    }
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    checksum_files=[]
    for p in sorted(x for x in root.rglob('*') if x.is_file()):
        rel=p.relative_to(root)
        if any(part in EXCLUDE_PARTS for part in rel.parts) or (rel.parts and rel.parts[0] in EXCLUDE_TOP_LEVEL) or p.name=='CHECKSUMS.sha256' or p.suffix.lower() in EXCLUDE_SUFFIXES: continue
        checksum_files.append((p,rel))
    (root/'CHECKSUMS.sha256').write_text(''.join(f'{sha256_file(p)}  {str(rel).replace(os.sep,"/")}\n' for p,rel in checksum_files),encoding='utf-8')
    output=Path(args.output).expanduser().resolve() if args.output else root.parent/f'kopfsprung-v{version}.zip'
    if output.exists(): output.unlink()
    root_name=root.name
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(x for x in root.rglob('*') if x.is_file()):
            rel=p.relative_to(root)
            if any(part in EXCLUDE_PARTS for part in rel.parts) or (rel.parts and rel.parts[0] in EXCLUDE_TOP_LEVEL) or p.suffix.lower() in EXCLUDE_SUFFIXES: continue
            info=zipfile.ZipInfo(f'{root_name}/{str(rel).replace(os.sep,"/")}',FIXED_ZIP_TIME)
            mode=p.stat().st_mode & 0o777
            info.external_attr=(mode & 0xFFFF)<<16
            info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    report={'zip':str(output),'zip_sha256':sha256_file(output),'zip_bytes':output.stat().st_size,'version':version,'components':manifest['components'],'files_in_zip':len(zipfile.ZipFile(output).infolist())}
    print(json.dumps(report,indent=2,ensure_ascii=False)); return 0

if __name__=='__main__': raise SystemExit(main())
