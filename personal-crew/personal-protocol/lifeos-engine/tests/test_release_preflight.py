from __future__ import annotations

import io
import tarfile
from pathlib import Path

import pytest

from runtime.release import (
    ReleaseError,
    check_wheel_install,
    create_final_zip,
    create_recovery_archive,
    scan_secrets,
    verify_manifest,
    verify_recovery_archive,
    write_manifest,
)

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_round_trip_and_change_detection(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "README.md").write_text("hello", encoding="utf-8")
    write_manifest(root)
    assert verify_manifest(root)["valid"] is True
    (root / "README.md").write_text("changed", encoding="utf-8")
    assert verify_manifest(root)["valid"] is False


def test_manifest_ignores_macos_metadata_and_readiness_receipt(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "README.md").write_text("hello", encoding="utf-8")
    (root / ".DS_Store").write_bytes(b"metadata")
    (root / "RELEASE_READINESS.json").write_text("{}\n", encoding="utf-8")
    write_manifest(root)
    report = verify_manifest(root)
    assert report["valid"] is True
    assert report["extra"] == []
    assert report["missing"] == []


def test_recovery_archive_is_verified_and_has_one_safe_root(tmp_path: Path) -> None:
    root = tmp_path / "lifeos-mini"
    root.mkdir()
    (root / "README.md").write_text("mini", encoding="utf-8")
    (root / "RELEASE_READINESS.json").write_text('{"status":"PASS"}\n', encoding="utf-8")
    output = tmp_path / "recovery.tar.gz"
    report = create_recovery_archive(root, output)
    verified = verify_recovery_archive(output)
    assert report["verification"] == "PASS"
    assert verified["sha256"] == report["sha256"]
    with tarfile.open(output, "r:*") as handle:
        names = set(handle.getnames())
    assert "lifeos-mini/RELEASE_READINESS.json" in names


def test_archive_path_traversal_is_rejected(tmp_path: Path) -> None:
    archive = tmp_path / "bad.tar.gz"
    with tarfile.open(archive, "w:gz") as handle:
        info = tarfile.TarInfo("../escape")
        info.size = 1
        handle.addfile(info, io.BytesIO(b"x"))
    with pytest.raises(ReleaseError, match="unsafe"):
        verify_recovery_archive(archive)


def test_secret_scanner_detects_private_key_and_api_key(tmp_path: Path) -> None:
    (tmp_path / "bad.py").write_text(
        'key="' + ('sk-' + 'proj-' + 'ABCDEFGHIJKLMNOPQRSTUVWXYZ123456') + '"\n'
        + ("-----BEGIN " + "PRIVATE KEY-----\n"),
        encoding="utf-8",
    )
    assert scan_secrets(tmp_path)["status"] == "FAIL"


def test_final_zip_stays_gated(tmp_path: Path) -> None:
    with pytest.raises(ReleaseError, match="explicit authorization"):
        create_final_zip(ROOT, tmp_path / "lifeos.zip")


def test_clean_wheel_build_and_isolated_install() -> None:
    result = check_wheel_install(ROOT)
    assert result["status"] == "PASS", result
    assert all(result["checks"].values())


def test_preflight_excludes_its_own_module_and_avoids_empty_shards(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import subprocess
    import runtime.release as release

    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_regular.py").write_text("def test_regular(): assert True\n", encoding="utf-8")
    (tests / "test_release_preflight.py").write_text(
        "raise RuntimeError('must never be selected by preflight')\n", encoding="utf-8"
    )

    class Validation:
        def as_dict(self):
            return {"passed": True, "checks": []}

    class Evaluator:
        def __init__(self, _root):
            pass

        def run(self):
            return {"status": "PASS", "passed": 1, "failed": 0, "total": 1}

    calls = []

    def fake_run(command, **_kwargs):
        calls.append(command)
        if "evaluate" in command:
            return subprocess.CompletedProcess(
                command, 0,
                stdout='{"status":"PASS","passed":1,"failed":0,"total":1}\n',
                stderr="",
            )
        return subprocess.CompletedProcess(command, 0, stdout="1 passed\n", stderr="")

    monkeypatch.setattr(release, "validate_repository", lambda _root: Validation())
    monkeypatch.setattr(release, "AdversarialEvaluator", Evaluator)
    monkeypatch.setattr(release, "scan_secrets", lambda _root: {"status": "PASS", "findings": []})
    monkeypatch.setattr(release.subprocess, "run", fake_run)

    result = release.run_preflight(tmp_path, run_packaging=False)
    assert result.status == "PASS"
    assert len(calls) == 2
    rendered = [" ".join(str(item) for item in call) for call in calls]
    evaluation = next(call for call in rendered if "evaluate" in call)
    selected = next(call for call in rendered if "pytest" in call)
    assert "evaluate" in evaluation
    assert "tests/test_regular.py" in selected
    assert "test_release_preflight.py" not in selected
