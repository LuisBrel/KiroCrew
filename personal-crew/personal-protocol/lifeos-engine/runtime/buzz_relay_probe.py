"""Synthetic, no-side-effect probe for the local Buzz relay boundary.

This module deliberately does not know how to start ACP, invoke ``buzz``, use
the network, or read credentials.  It proves only that a local Buzz outbox
artifact can be converted into a bounded runner request and that a synthetic
runner can return a verifiable receipt.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable, Mapping


class BuzzRelayProbeError(ValueError):
    """Raised when a probe input or synthetic receipt is invalid."""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class BuzzRelayProbe:
    """Read one local outbox artifact and hand it to an injected fake runner."""

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()

    def build_request(self, markdown_path: str | Path) -> dict[str, Any]:
        path = Path(markdown_path).resolve()
        if self.root not in path.parents:
            raise BuzzRelayProbeError("probe artifact must remain inside the LifeOS root")
        if path.suffix != ".md" or not path.is_file():
            raise BuzzRelayProbeError("probe requires an existing Markdown outbox artifact")
        content = path.read_bytes()
        return {
            "protocol": "lifeos-buzz-relay-probe/v1",
            "mode": "synthetic",
            "operation": "buzz.message.send",
            "artifact": {"name": path.name, "sha256": _sha256(content), "bytes": len(content)},
            "content": content.decode("utf-8"),
            "side_effects": {"network": False, "credentials": False, "acp_worker_start": False},
        }

    def dispatch(
        self,
        markdown_path: str | Path,
        runner: Callable[[Mapping[str, Any]], Mapping[str, Any]],
    ) -> dict[str, Any]:
        """Dispatch to a supplied in-process runner and validate its receipt."""
        request = self.build_request(markdown_path)
        response = dict(runner(request))
        if response.get("status") != "accepted" or not response.get("receipt_id"):
            raise BuzzRelayProbeError("synthetic runner did not return an accepted receipt")
        return {
            "status": "verified_synthetic",
            "receipt_id": str(response["receipt_id"]),
            "request": request,
            "runner": {"status": "accepted", "receipt_id": str(response["receipt_id"])},
        }


def load_probe_artifact(root: str | Path, json_path: str | Path) -> dict[str, Any]:
    """Read and minimally validate the paired publication metadata, without writing."""
    path = Path(json_path).resolve()
    root_path = Path(root).resolve()
    if root_path not in path.parents or path.suffix != ".json" or not path.is_file():
        raise BuzzRelayProbeError("probe metadata must be an existing JSON file inside the LifeOS root")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BuzzRelayProbeError("probe metadata is not readable JSON") from exc
    if not isinstance(value, dict) or not value.get("publication_id"):
        raise BuzzRelayProbeError("probe metadata lacks publication_id")
    return value
