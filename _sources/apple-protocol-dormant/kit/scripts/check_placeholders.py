#!/usr/bin/env python3
"""Flag unfinished production code without rejecting validators' sentinel vocabularies."""
from __future__ import annotations
import ast
import json
import re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SKIP=('examples/failure-cases/','fixtures/','docs/','tests/','agent-system/skills/','.git/','.build/','dist/','node_modules/','scripts/check_placeholders.py')
PATTERNS=[r'\bTODO\b',r'\bFIXME\b',r'''fatalError\(["']not implemented''',r'raise NotImplementedError',r'return\s+NotImplemented']
VALIDATOR_VOCABULARIES={'app-kit/scripts/visual_review.py','app-kit/scripts/release_preflight.py'}


def sentinel_spans(text: str, relative: str) -> list[tuple[int,int]]:
    if relative not in VALIDATOR_VOCABULARIES:
        return []
    try:tree=ast.parse(text)
    except SyntaxError:return []
    offsets=[0]
    for line in text.splitlines(keepends=True):offsets.append(offsets[-1]+len(line))
    spans=[]
    for node in ast.walk(tree):
        if isinstance(node,ast.Set):
            for item in node.elts:
                if isinstance(item,ast.Constant) and item.value in {'TODO','FIXME'}:
                    start=offsets[item.lineno-1]+item.col_offset
                    end=offsets[item.end_lineno-1]+item.end_col_offset
                    spans.append((start,end))
    return spans


def scan(root: Path) -> list[dict[str,object]]:
    violations=[]
    for path in root.rglob('*'):
        if not path.is_file():continue
        relative=path.relative_to(root);name=relative.as_posix()
        if any(part in {'.git','.local','.venv','.build','node_modules','dist','__pycache__'} or part.endswith('.xcodeproj') for part in relative.parts):continue
        if any(name.startswith(prefix) for prefix in SKIP):continue
        if name.startswith('app-kit/scripts/test_') or path.suffix.lower() not in {'.py','.ts','.tsx','.swift','.js','.mjs'}:continue
        text=path.read_text(encoding='utf-8',errors='replace');allowed=sentinel_spans(text,name)
        for pattern in PATTERNS:
            for match in re.finditer(pattern,text,re.IGNORECASE):
                if any(start<=match.start()<end for start,end in allowed):continue
                violations.append({'path':name,'line':text.count('\n',0,match.start())+1,'pattern':pattern})
    return violations

if __name__=='__main__':
    violations=scan(ROOT)
    print(json.dumps({'status':'FAIL' if violations else 'PASS','violations':violations,'scope':'Production-code placeholders; explicit test fixtures and validator sentinel literals are not unfinished work.'},indent=2))
    raise SystemExit(bool(violations))
