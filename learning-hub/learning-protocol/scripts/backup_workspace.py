#!/usr/bin/env python3
"""Create a timestamped ZIP backup of an KopfSprung workspace with a hash manifest."""
from __future__ import annotations
import argparse,json,zipfile
from datetime import datetime,timezone
from pathlib import Path
from _common import require_workspace,sha256_file,utc_now


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--workspace',required=True); ap.add_argument('--output-dir'); ap.add_argument('--include-backups',action='store_true'); args=ap.parse_args(); ws=require_workspace(args.workspace)
    outdir=Path(args.output_dir).expanduser().resolve() if args.output_dir else ws/'backups'; outdir.mkdir(parents=True,exist_ok=True); stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'); out=outdir/f'{ws.name}-{stamp}.zip'; files=[]
    for p in sorted(x for x in ws.rglob('*') if x.is_file()):
        if p==out: continue
        rel=p.relative_to(ws)
        if not args.include_backups and rel.parts and rel.parts[0]=='backups': continue
        files.append((p,rel))
    manifest={'schema_version':'1.0','workspace_name':ws.name,'created_at':utc_now(),'files':[{'path':str(rel),'size':p.stat().st_size,'sha256':sha256_file(p)} for p,rel in files]}
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p,rel in files: z.write(p,arcname=str(rel))
        z.writestr('_backup_manifest.json',json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'backup':str(out),'files':len(files),'sha256':sha256_file(out)},indent=2)); return 0
if __name__=='__main__': raise SystemExit(main())
