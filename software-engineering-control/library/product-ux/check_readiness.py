from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker


def check(path: Path, schema_path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value), key=lambda item: list(item.path))
    findings = [{"path": ".".join(str(part) for part in error.path), "message": error.message} for error in errors]
    if not errors:
        risky = bool(value.get("privacy_data")) or bool(value.get("rollout"))
        if risky and (not value.get("rollout") or not value.get("rollback")):
            findings.append({"path": "rollout", "message": "risky changes require both rollout and rollback"})
        for event in value.get("analytics_events", []):
            if event.get("sensitive_data_allowed") is not False:
                findings.append({"path": f"analytics_events.{event.get('name', '?')}", "message": "sensitive analytics data must be explicitly forbidden"})
    active_waiver = any(
        datetime.fromisoformat(item["expires_at"].replace("Z", "+00:00")) > datetime.now(timezone.utc)
        for item in value.get("waivers", []) if item.get("expires_at")
    )
    status = "PASS" if not findings else "WAIVED" if active_waiver else "BLOCKED"
    return {"status": status, "findings": findings, "waiver_active": active_waiver}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("document", type=Path)
    parser.add_argument("--schema", type=Path,
                        default=Path(__file__).resolve().parents[1] / "schemas" / "product-readiness.schema.json")
    args = parser.parse_args()
    result = check(args.document, args.schema)
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result["status"] in {"PASS", "WAIVED"} else 2)


if __name__ == "__main__":
    main()
