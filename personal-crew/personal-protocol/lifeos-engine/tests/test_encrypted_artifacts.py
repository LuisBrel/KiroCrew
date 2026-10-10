from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

from runtime.cli import main
from runtime.dispatcher import DispatchError
from runtime.encryption import (
    EncryptedArtifactManager,
    EncryptionError,
    MAGIC,
)
from runtime.store import LifeStore


ROOT = Path(__file__).resolve().parents[1]
PASSPHRASE = "correct horse battery staple"


def test_encrypted_backup_round_trip_without_plain_backup_record(runtime, tmp_path: Path) -> None:
    goal_id = runtime.services.create_goal(
        "Preserve this goal", why="encrypted backup verification"
    )
    encrypted = tmp_path / "lifeos.backup.enc"
    report = runtime.services.backup_state_encrypted(
        encrypted, PASSPHRASE, actor="user", principal="user"
    )
    assert report["artifact_kind"] == "database_backup"
    assert encrypted.is_file()
    assert encrypted.stat().st_mode & 0o077 == 0
    assert b"SQLite format 3" not in encrypted.read_bytes()[:128]
    assert runtime.store.query(["backup_record"], max_sensitivity="restricted") == []
    records = runtime.store.query(["encrypted_artifact"], max_sensitivity="restricted")
    assert [row["id"] for row in records] == [report["record_id"]]

    restored = tmp_path / "restored.db"
    result = runtime.services.restore_state_encrypted(
        encrypted, restored, PASSPHRASE, principal="user"
    )
    assert result["integrity"] == "ok"
    recovered = LifeStore(restored, ROOT)
    try:
        assert recovered.get(goal_id, include_sealed=True)["payload"]["title"] == "Preserve this goal"
        assert recovered.integrity_check() == "ok"
    finally:
        recovered.close()


def test_encrypted_export_round_trip_and_import_validation(runtime, tmp_path: Path) -> None:
    runtime.services.create_goal("Encrypted export goal")
    encrypted = tmp_path / "state.jsonl.enc"
    runtime.services.export_state_encrypted(
        encrypted, PASSPHRASE, actor="user", principal="user"
    )
    target = tmp_path / "state.jsonl"
    result = runtime.services.decrypt_state_export(
        encrypted, target, PASSPHRASE, principal="user"
    )
    assert result["artifact_kind"] == "portable_export"
    lines = [json.loads(line) for line in target.read_text(encoding="utf-8").splitlines()]
    assert any(row.get("kind") == "object" for row in lines)
    validation = runtime.services.import_state(target, dry_run=True, principal="user")
    assert validation["status"] == "validated"


def test_wrong_passphrase_tamper_and_existing_output_fail_closed(runtime, tmp_path: Path) -> None:
    encrypted = tmp_path / "state.enc"
    runtime.services.export_state_encrypted(
        encrypted, PASSPHRASE, actor="user", principal="user"
    )
    wrong_target = tmp_path / "wrong.jsonl"
    with pytest.raises(EncryptionError, match="wrong passphrase|tampered"):
        runtime.services.decrypt_state_export(
            encrypted, wrong_target, "this is the wrong passphrase", principal="user"
        )
    assert not wrong_target.exists()

    tampered = tmp_path / "tampered.enc"
    data = bytearray(encrypted.read_bytes())
    data[-20] ^= 0x01
    tampered.write_bytes(data)
    with pytest.raises(EncryptionError, match="wrong passphrase|tampered"):
        runtime.services.decrypt_state_export(
            tampered, tmp_path / "tampered.jsonl", PASSPHRASE, principal="user"
        )

    with pytest.raises(EncryptionError, match="output exists"):
        runtime.services.export_state_encrypted(
            encrypted, PASSPHRASE, actor="user", principal="user"
        )


def test_envelope_rejects_unbounded_kdf_parameters_before_derivation(runtime, tmp_path: Path) -> None:
    encrypted = tmp_path / "state.enc"
    runtime.services.export_state_encrypted(
        encrypted, PASSPHRASE, actor="user", principal="user"
    )
    data = bytearray(encrypted.read_bytes())
    offset = len(MAGIC)
    header_length = struct.unpack(">I", data[offset : offset + 4])[0]
    start = offset + 4
    header = bytes(data[start : start + header_length])
    assert b'"n":16384' in header
    header = header.replace(b'"n":16384', b'"n":99999')
    data[start : start + header_length] = header
    malicious = tmp_path / "malicious-kdf.enc"
    malicious.write_bytes(data)
    with pytest.raises(EncryptionError, match="KDF parameters"):
        EncryptedArtifactManager.decrypt_file(
            malicious, tmp_path / "out.jsonl", PASSPHRASE
        )


def test_dispatcher_requires_explicit_user_and_trace_does_not_store_passphrase(runtime, tmp_path: Path) -> None:
    output = tmp_path / "dispatcher.enc"
    with pytest.raises(DispatchError, match="explicit user authorization"):
        runtime.dispatcher.dispatch(
            "life_orchestrator",
            "export_state_encrypted",
            path=str(output),
            passphrase=PASSPHRASE,
        )
    result = runtime.dispatcher.dispatch(
        "life_orchestrator",
        "export_state_encrypted",
        principal="user",
        path=str(output),
        passphrase=PASSPHRASE,
    )
    assert result.result["artifact_kind"] == "portable_export"
    traces = runtime.services.inspect_traces(skill_id="export_state_encrypted", limit=20)
    serialized = json.dumps(traces, ensure_ascii=False)
    assert PASSPHRASE not in serialized
    assert "passphrase" in serialized  # argument key is allowed; the secret value is not.


def test_cli_reads_passphrase_from_environment_not_command_line(tmp_path: Path, monkeypatch, capsys) -> None:
    db = tmp_path / "lifeos.db"
    encrypted = tmp_path / "cli.backup.enc"
    restored = tmp_path / "cli-restored.db"
    monkeypatch.setenv("TEST_LIFEOS_SECRET", PASSPHRASE)
    common = ["--root", str(ROOT), "--db", str(db)]
    assert main(common + [
        "secure", "backup", str(encrypted), "--passphrase-env", "TEST_LIFEOS_SECRET"
    ]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["artifact_kind"] == "database_backup"
    assert main(common + [
        "secure", "restore", str(encrypted), str(restored),
        "--passphrase-env", "TEST_LIFEOS_SECRET"
    ]) == 0
    restored_payload = json.loads(capsys.readouterr().out)
    assert restored_payload["integrity"] == "ok"

    monkeypatch.delenv("TEST_LIFEOS_SECRET")
    assert main(common + [
        "secure", "export", str(tmp_path / "missing-secret.enc"),
        "--passphrase-env", "TEST_LIFEOS_SECRET"
    ]) == 2
    error = json.loads(capsys.readouterr().err)
    assert "never accepts passphrases as command-line values" in error["message"]
