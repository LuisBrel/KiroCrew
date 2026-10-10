"""Shared teaching-asset guidance embedded in authoring and tutor handoffs."""
from pathlib import Path

POLICY_PATH = "docs/design/teaching-asset-selection.md"
ROOT = Path(__file__).resolve().parents[1]

def asset_teaching_guidance():
    return (ROOT / POLICY_PATH).read_text(encoding="utf-8").strip()
