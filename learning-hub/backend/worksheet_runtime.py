"""Availability of the shipped browser worksheet and its offline execution assets."""
import json
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
ROOT = APP_ROOT / "runtime" / "worksheet"
CORE = ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm.gz", "python_stdlib.zip", "pyodide-lock.json")


def available(language):
    if not (APP_ROOT / "ui" / "app" / "views" / "tutor-worksheet.mjs").is_file():
        return False
    if language == "scratchpad":
        return True
    try:
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        assets = CORE + ((manifest["packages"]["sqlite3"],) if language == "sql" else ())
        return all(name in manifest["assets"] and (ROOT / name).is_file() for name in assets) and all(
            (ROOT / name).is_file() for name in ("kernel.js", "frame.js"))
    except (OSError, ValueError, KeyError, TypeError):
        return False
