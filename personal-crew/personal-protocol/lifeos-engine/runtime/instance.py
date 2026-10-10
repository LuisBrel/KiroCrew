"""External runtime-state bootstrap and operational doctor."""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import uuid
from pathlib import Path

from .paths import default_data_dir, ensure_private_dir
from .store import utc_now


class InstanceError(RuntimeError):
    pass


class InstanceManager:
    def __init__(self, state_root=None):
        self.state_root = Path(state_root or default_data_dir()).expanduser().resolve()

    def db_path_for(self, security_profile: str) -> Path:
        profile = {
            "development_plain": "development_plaintext",
            "encrypted": "encrypted_memory",
        }.get(security_profile, security_profile)
        name = "lifeos.db.enc" if profile == "encrypted_memory" else "lifeos.db"
        return self.state_root / "state" / name

    @property
    def db_path(self):
        config = self.state_root / "config" / "instance.json"
        profile = "development_plaintext"
        if config.is_file():
            try:
                profile = json.loads(config.read_text(encoding="utf-8")).get(
                    "security_profile", profile
                )
            except Exception:
                pass
        return self.db_path_for(profile)

    def init(self, *, security_profile="development_plaintext", secret_refs=None):
        aliases = {
            "development_plain": "development_plaintext",
            "encrypted": "encrypted_memory",
        }
        security_profile = aliases.get(security_profile, security_profile)
        if security_profile not in {
            "development_plaintext",
            "encrypted_memory",
            "encrypted_volume",
            "sqlcipher",
        }:
            raise InstanceError("unknown security profile")
        for directory in ["config", "state", "backups", "exports", "logs"]:
            ensure_private_dir(self.state_root / directory)
        config = self.state_root / "config" / "instance.json"
        if config.exists():
            payload = json.loads(config.read_text(encoding="utf-8"))
        else:
            for reference in secret_refs or []:
                if "=" in reference:
                    raise InstanceError(
                        "secret references must be names, not NAME=value"
                    )
            payload = {
                "instance_id": str(uuid.uuid4()),
                "created_at": utc_now(),
                "security_profile": security_profile,
                "storage_backend": (
                    "encrypted_memory"
                    if security_profile == "encrypted_memory"
                    else "plaintext"
                ),
                "secret_refs": secret_refs or [],
                "telemetry": False,
            }
            config.write_text(
                json.dumps(payload, indent=2) + "\n", encoding="utf-8"
            )
            try:
                os.chmod(config, 0o600)
            except OSError:
                pass
        return {
            "state_root": str(self.state_root),
            "db_path": str(self.db_path_for(payload["security_profile"])),
            "instance": payload,
        }

    def doctor(self, root=None):
        checks = {}
        checks["python"] = sys.version_info >= (3, 11)
        checks["state_root_writable"] = os.access(
            self.state_root if self.state_root.exists() else self.state_root.parent,
            os.W_OK,
        )
        db = sqlite3.connect(":memory:")
        try:
            checks["sqlite_json"] = (
                db.execute("SELECT json_valid('{}')").fetchone()[0] == 1
            )
            checks["sqlite_serialize"] = hasattr(db, "serialize") and hasattr(
                db, "deserialize"
            )
            try:
                db.execute("CREATE VIRTUAL TABLE x USING fts5(t)")
                checks["sqlite_fts5"] = True
            except sqlite3.OperationalError:
                checks["sqlite_fts5"] = False
        finally:
            db.close()
        if root:
            checks["state_outside_source"] = not str(self.state_root).startswith(
                str(Path(root).resolve())
            )
        return {
            "status": "PASS" if all(checks.values()) else "FAIL",
            "checks": checks,
            "state_root": str(self.state_root),
        }
