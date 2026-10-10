"""List, or explicitly remove, only Python bytecode caches under this package.

Never deletes generated guides, environments, source files, learner workspaces,
render receipts or backup directories. Symlinks are not traversed.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]


def candidates(root: Path):
    root=Path(root).resolve()
    for base,dirs,_ in os.walk(root,followlinks=False):
        dirs[:]=[n for n in dirs if n not in {'.venv','venv','output','workspaces','.git','node_modules'} and not (Path(base)/n).is_symlink()]
        if '__pycache__' in dirs:
            candidate=Path(base)/'__pycache__';dirs.remove('__pycache__')
            if candidate.resolve().is_relative_to(root):yield candidate


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true');a=parser.parse_args()
    paths=list(candidates(ROOT))
    if a.apply:
        for path in paths:shutil.rmtree(path)
    print(json.dumps({'applied':a.apply,'bytecode_caches':[p.relative_to(ROOT).as_posix() for p in paths]},indent=2))
