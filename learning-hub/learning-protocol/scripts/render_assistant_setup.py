#!/usr/bin/env python3
"""Render a copy/paste assistant setup sheet from the bundled manifest."""
from __future__ import annotations
import argparse,json
from pathlib import Path


def main()->int:
    root=Path(__file__).resolve().parents[1]
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--assistant-id',default='kopfsprung-all-in-one'); ap.add_argument('--output'); args=ap.parse_args()
    manifest=json.loads((root/'agents/assistant-manifest.json').read_text(encoding='utf-8'))
    assistant=next((a for a in manifest.get('assistants',[]) if a.get('id')==args.assistant_id),None)
    if not assistant:
        available=', '.join(a.get('id','') for a in manifest.get('assistants',[])); raise SystemExit(f'Unknown assistant ID: {args.assistant_id}. Available: {available}')
    rules_path=root/assistant['rules_file']; rules=rules_path.read_text(encoding='utf-8')
    lines=[f"# Assistant Setup — {assistant['name']}",'',f"- **ID:** `{assistant['id']}`",f"- **Avatar:** {assistant.get('avatar','')}",f"- **Description:** {assistant.get('description','')}",f"- **Recommended backend:** {assistant.get('recommended_backend','')}",f"- **Rules source:** `{assistant['rules_file']}`",'', '## Enable these Skills','']+[f"- `{s}`" for s in assistant.get('skills',[])]+['','## Paste into the Rules editor','', '```markdown', rules.rstrip(), '```','']
    text='\n'.join(lines)
    if args.output:
        out=Path(args.output).expanduser().resolve(); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(text,encoding='utf-8'); print(out)
    else: print(text)
    return 0
if __name__=='__main__': raise SystemExit(main())
