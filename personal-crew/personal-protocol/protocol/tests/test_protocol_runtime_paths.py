from pathlib import Path

from personal.protocol.runtime.protocol_runtime_paths import (
    protocol_path,
    protocol_path_aliases,
    protocol_root,
    repository_root,
)


def test_paths_follow_configured_checkout(monkeypatch, tmp_path: Path) -> None:
    root = tmp_path / "agents-copy"
    (root / "personal-protocol" / "protocol").mkdir(parents=True)
    monkeypatch.setenv("AGENTS_ROOT", str(root))
    monkeypatch.delenv("PROTOCOL_ROOT", raising=False)

    assert repository_root() == root.resolve()
    assert protocol_root() == (root / "personal-protocol" / "protocol").resolve()
    assert protocol_path("manifest.yaml") == protocol_root() / "manifest.yaml"


def test_legacy_alias_is_only_an_audit_compatibility_path(monkeypatch, tmp_path: Path) -> None:
    root = tmp_path / "agents-copy"
    (root / "personal-protocol" / "protocol").mkdir(parents=True)
    monkeypatch.setenv("AGENTS_ROOT", str(root))
    monkeypatch.delenv("PROTOCOL_ROOT", raising=False)

    aliases = protocol_path_aliases("runtime/protocol_no_mcp_server.sh")
    assert str(root / "personal-protocol" / "protocol" / "runtime/protocol_no_mcp_server.sh") in aliases
    assert str(root / "personal" / "protocol" / "runtime/protocol_no_mcp_server.sh") in aliases
