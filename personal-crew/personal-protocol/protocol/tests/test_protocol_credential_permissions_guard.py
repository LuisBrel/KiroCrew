from __future__ import annotations

import os
from pathlib import Path

from personal.protocol.runtime.protocol_credential_permissions_guard import apply_permissions, inspect_permissions


def test_permissions_guard_only_targets_exact_sensitive_roots(tmp_path: Path) -> None:
    (tmp_path / "agents" / "logs").mkdir(parents=True)
    (tmp_path / "agents" / "retention").mkdir(parents=True)
    (tmp_path / "agents").mkdir(exist_ok=True)
    log = tmp_path / "agents" / "logs" / "one.log"
    retention = tmp_path / "agents" / "retention" / "one.db"
    managed = tmp_path / "agents" / "managed-agents.json"
    for path in (log, retention, managed):
        path.write_text("x", encoding="utf-8")
        os.chmod(path, 0o644)

    report = inspect_permissions(tmp_path)
    assert report["target_files"] == 2
    assert report["unsafe_target_files"] == 2
    apply_permissions(tmp_path)
    assert inspect_permissions(tmp_path)["unsafe_target_files"] == 0
    assert (managed.stat().st_mode & 0o077) == 0o644 & 0o077
