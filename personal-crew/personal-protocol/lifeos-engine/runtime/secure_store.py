"""At-rest security profile and deployment attestation gate."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


class StorageSecurityError(PermissionError):
    pass


class SecureStoreGateway:
    def __init__(
        self,
        store,
        *,
        security_profile="development_plaintext",
        attestation_path=None,
        state_root=None,
    ):
        self.store = store
        self.security_profile = {
            "development_plain": "development_plaintext"
        }.get(security_profile, security_profile)
        self.state_root = Path(state_root or store.path.parent).resolve()
        self.attestation_path = (
            Path(attestation_path).resolve() if attestation_path else None
        )

    def _attested(self) -> bool:
        # A concrete encrypted backend is stronger evidence than a deployment
        # assertion and is reported directly by the store implementation.
        if getattr(self.store, "at_rest_encryption_verified", False):
            return True
        if self.security_profile == "development_plaintext":
            return False
        if not self.attestation_path or not self.attestation_path.is_file():
            return False
        try:
            payload = json.loads(self.attestation_path.read_text(encoding="utf-8"))
            allowed = {
                "version",
                "profile",
                "state_root",
                "issued_at",
                "expires_at",
                "assertion",
            }
            if set(payload) != allowed or payload["version"] != 1:
                return False
            if payload["profile"] != self.security_profile:
                return False
            if Path(payload["state_root"]).resolve() != self.state_root:
                return False
            now = datetime.now(timezone.utc)
            issued = datetime.fromisoformat(
                payload["issued_at"].replace("Z", "+00:00")
            )
            expires = datetime.fromisoformat(
                payload["expires_at"].replace("Z", "+00:00")
            )
            return (
                issued <= now < expires
                and payload["assertion"]
                == "deployment-owner-verified-at-rest-encryption"
            )
        except Exception:
            return False

    def put(self, object_type, payload, **kwargs):
        sensitivity = kwargs.get("sensitivity", "ordinary")
        privacy = kwargs.get("privacy_mode", "normal")
        if sensitivity in {"sensitive", "restricted"} or privacy == "sealed":
            if not self._attested():
                raise StorageSecurityError(
                    "restricted storage requires verified at-rest encryption"
                )
        return self.store.put(object_type, payload, **kwargs)
