import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import json
from runtime.repository_validation import validate_repository
if __name__=='__main__':
 r=validate_repository(Path(__file__).resolve().parents[1]);print(json.dumps(r.as_dict(),indent=2));raise SystemExit(0 if r.passed else 1)