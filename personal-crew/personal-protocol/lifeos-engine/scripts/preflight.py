"""Run the complete source/package preflight and freeze its evidence receipt."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from runtime.release import run_preflight, write_readiness


def main() -> int:
    result = run_preflight(ROOT)
    payload = result.as_dict()

    reports = ROOT / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    (reports / "PREFLIGHT_FINAL.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    readiness_path = write_readiness(ROOT, result)
    readiness = json.loads(readiness_path.read_text(encoding="utf-8"))
    deterministic_path = reports / "DETERMINISTIC_FINAL.json"
    if deterministic_path.is_file():
        readiness["deterministic_validation"] = json.loads(
            deterministic_path.read_text(encoding="utf-8")
        )
    readiness["final_zip_created"] = False
    readiness["temporary_recovery_archive"] = {
        "status": "created only after the source manifest is frozen",
        "receipt": "external sidecar is authoritative",
    }
    readiness_path.write_text(
        json.dumps(readiness, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if result.status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
