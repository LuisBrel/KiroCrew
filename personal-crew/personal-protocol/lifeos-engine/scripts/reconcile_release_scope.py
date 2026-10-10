#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from runtime.release_scope import write_release_scope

payload = write_release_scope(ROOT)
print(json.dumps({
    "version": payload["version"],
    "skills_total": payload["skills_total"],
    "counts": payload["counts"],
    "internal_scope_resolved": payload["internal_scope_resolved"],
}, indent=2))
