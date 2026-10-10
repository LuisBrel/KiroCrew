from __future__ import annotations
import os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for rel in ["packages/apple-agents-core/src","packages/apple-agents-cli/src","apps/control-plane-api/src","packages/apple-project-generator/src","packages/knowledge-updater/src","packages/device-quality-lab/src"]:
    sys.path.insert(0,str(ROOT/rel))
os.environ.setdefault("APPLE_AGENTS_WORKSPACE",str(ROOT))
