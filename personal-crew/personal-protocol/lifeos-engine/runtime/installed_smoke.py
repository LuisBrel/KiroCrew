"""Single-process installed-wheel smoke receipt.

The release gate invokes this module from an isolated wheel target. Keeping the
smoke in one child process avoids platform-specific stalls caused by launching
many short-lived Python interpreters after the full test suite, while still
exercising the installed package, encrypted store, command boundary, catalogs,
and evaluator.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from .app import build_runtime
from .encrypted_store import MAGIC as ENCRYPTED_DATABASE_MAGIC
from .evaluation import AdversarialEvaluator
from .repository_validation import validate_runtime_install


def run_installed_smoke() -> dict:
    root = Path(__file__).resolve().parents[1]
    data_root_value = os.environ.get("LIFEOS_DATA_DIR")
    if not data_root_value:
        raise RuntimeError("LIFEOS_DATA_DIR is required for installed smoke")
    data_root = Path(data_root_value).expanduser().resolve()
    data_root.mkdir(parents=True, exist_ok=True)
    db_secret = os.environ.get("LIFEOS_WHEEL_DB_SECRET")
    if not db_secret:
        raise RuntimeError("installed smoke secrets are not configured")

    agents = len(json.loads((root / "config/agents.json").read_text())["agents"])
    skills = len(json.loads((root / "config/skills.json").read_text())["skills"])
    schemas = len(list((root / "schemas").glob("*.schema.json")))

    encrypted_path = data_root / "encrypted" / "state" / "lifeos.db.enc"
    encrypted = build_runtime(
        root,
        encrypted_path,
        storage_backend="encrypted_memory",
        passphrase=db_secret,
    )
    try:
        encrypted_health = encrypted.services.system_health()
        encrypted_status = encrypted.store.storage_status()
    finally:
        encrypted.close()

    encrypted_bytes = encrypted_path.read_bytes()

    plain = build_runtime(root, data_root / "plain" / "state" / "lifeos.db")
    try:
        plain_health = plain.services.system_health()
        models = plain.services.model_status()
        journal = plain.services.journal_add("wheel smoke", privacy="temporary")
    finally:
        plain.close()

    validation = validate_runtime_install(root).as_dict()
    adversarial = AdversarialEvaluator(root).run("temporary_journal")

    checks = {
        "sqlite_integrity": plain_health.get("integrity") == "ok",
        "agent_count": agents > 0,
        "skill_count": skills > 0,
        "schema_count": schemas > 0,
        "model_default_disabled": models.get("default_provider") == "disabled",
        "model_raw_persistence_disabled": (
            models.get("raw_prompt_persistence") is False
            and models.get("raw_context_persistence") is False
            and models.get("credentials_persistence") is False
        ),
        "installed_validation": validation.get("passed") is True,
        "temporary_non_persistence": journal.get("persisted") is False,
        "installed_adversarial": adversarial.get("status") == "PASS",
        "encrypted_store_integrity": (
            encrypted_health.get("integrity") == "ok"
            and encrypted_status.get("encrypted_at_rest") is True
        ),
        "encrypted_store_ciphertext": (
            encrypted_bytes.startswith(ENCRYPTED_DATABASE_MAGIC)
            and b"SQLite format 3" not in encrypted_bytes
        ),
    }
    return {
        "status": "PASS" if all(checks.values()) else "FAIL",
        "checks": checks,
        "catalogs": {"agents": agents, "skills": skills, "schemas": schemas},
        "validation_failures": [
            check for check in validation.get("checks", [])
            if check.get("status") != "PASS"
        ],
    }


def main() -> int:
    result = run_installed_smoke()
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
