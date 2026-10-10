#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib
from pathlib import Path
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("directory",type=Path); ap.add_argument("--output",type=Path)
    a=ap.parse_args(); root=a.directory.resolve(); out=a.output or root/"CHECKSUMS.sha256"
    lines=[]
    for p in sorted(root.rglob("*"),key=lambda x:x.relative_to(root).as_posix()):
        if p.is_file() and p.resolve()!=out.resolve(): lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}")
    out.write_text("\n".join(lines)+"\n"); print(f"wrote {len(lines)} checksums to {out}")
if __name__=="__main__": main()
