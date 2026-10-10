#!/usr/bin/env python3
from pathlib import Path
import argparse,json,sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from runtime.release_audit import ReleaseAudit

def main():
 p=argparse.ArgumentParser(); p.add_argument('--root',default=str(Path(__file__).resolve().parents[1])); p.add_argument('--output')
 a=p.parse_args(); report=ReleaseAudit(a.root).run()
 text=json.dumps(report,indent=2)
 if a.output: Path(a.output).write_text(text+'\n')
 print(text); return 0 if report['pass'] else 1
if __name__=='__main__': raise SystemExit(main())
