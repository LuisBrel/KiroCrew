"""Reproducible manifest, preflight, recovery archive, and final-release gates."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable

from .evaluation import AdversarialEvaluator
from .repository_validation import validate_repository
from .store import utc_now


EXCLUDED_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "build", "dist"}
STATE_DIRS = {"data", "exports", "backups", "logs", "quarantine"}
EXCLUDED_FILES = {"MANIFEST.sha256", "RELEASE_READINESS.json"}
SECRET_PATTERNS = {
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "openai_key": re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "generic_bearer": re.compile(r"(?i)authorization\s*:\s*bearer\s+[A-Za-z0-9._~+/=-]{20,}"),
}


class ReleaseError(RuntimeError):
    pass


@dataclass
class PreflightResult:
    status: str
    repository_validation: dict[str, Any]
    test_status: str
    test_output: str
    adversarial_status: str
    adversarial_summary: dict[str, Any]
    packaging_status: str
    packaging_summary: dict[str, Any]
    secret_scan: dict[str, Any]
    created_at: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _is_release_file(root: Path, path: Path) -> bool:
    rel = path.relative_to(root)
    if path.name == ".DS_Store":
        return False
    if any(part in EXCLUDED_DIRS or part.endswith(".egg-info") for part in rel.parts):
        return False
    if path.name in EXCLUDED_FILES:
        return False
    if rel.parts and rel.parts[0] in STATE_DIRS and path.name != ".gitkeep":
        return False
    if path.suffix in {".pyc", ".pyo"}:
        return False
    if path.name.endswith((".db", ".sqlite", ".sqlite3", ".log")):
        return False
    return path.is_file()


def release_files(root: str | Path) -> list[Path]:
    root = Path(root).resolve()
    return sorted(
        (p for p in root.rglob("*") if _is_release_file(root, p)),
        key=lambda p: p.relative_to(root).as_posix(),
    )


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_manifest(root: str | Path, output: str | Path | None = None) -> dict[str, Any]:
    root = Path(root).resolve()
    output = Path(output or root / "MANIFEST.sha256")
    rows = []
    for path in release_files(root):
        rel = path.relative_to(root).as_posix()
        rows.append((sha256_file(path), rel))
    output.write_text("".join(f"{digest}  {rel}\n" for digest, rel in rows), encoding="utf-8")
    try:
        os.chmod(output, 0o600)
    except OSError:
        pass
    return {"path": str(output), "entries": len(rows), "sha256": sha256_file(output)}


def verify_manifest(root: str | Path, manifest: str | Path | None = None) -> dict[str, Any]:
    root = Path(root).resolve()
    manifest = Path(manifest or root / "MANIFEST.sha256")
    if not manifest.is_file():
        raise ReleaseError("manifest not found")
    expected = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        if rel.startswith("/") or ".." in Path(rel).parts:
            raise ReleaseError("unsafe manifest path")
        expected[rel] = digest
    actual = {
        p.relative_to(root).as_posix(): sha256_file(p) for p in release_files(root)
    }
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    changed = sorted(k for k in set(expected) & set(actual) if expected[k] != actual[k])
    return {
        "valid": not (missing or extra or changed),
        "entries": len(expected),
        "missing": missing,
        "extra": extra,
        "changed": changed,
    }


def scan_secrets(root: str | Path) -> dict[str, Any]:
    root = Path(root).resolve()
    findings = []
    text_suffixes = {".py", ".md", ".json", ".toml", ".txt", ".yaml", ".yml", ".ini", ".cfg", ".sh"}
    for path in release_files(root):
        if path.suffix.lower() not in text_suffixes and path.name not in {"Dockerfile", "Makefile"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for name, pattern in SECRET_PATTERNS.items():
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                findings.append({"file": path.relative_to(root).as_posix(), "line": line, "pattern": name})
    return {"status": "PASS" if not findings else "FAIL", "findings": findings}


def check_wheel_install(root: str | Path) -> dict[str, Any]:
    """Build a wheel offline, install it to an isolated target, and smoke the installed CLI.

    Expected catalog sizes are derived from the source being packaged.  Hard-
    coded counts made the gate fail whenever the ontology or team registry grew
    even though source and installed artifacts were identical.
    """
    root = Path(root).resolve()
    python = os.environ.get("PYTHON", sys.executable)
    expected = {
        "agents": len(json.loads((root / "config/agents.json").read_text(encoding="utf-8"))["agents"]),
        "skills": len(json.loads((root / "config/skills.json").read_text(encoding="utf-8"))["skills"]),
        "schemas": len(list((root / "schemas").glob("*.schema.json"))),
    }
    with tempfile.TemporaryDirectory() as td:
        workspace = Path(td)
        wheel_dir = workspace / "wheel"
        target = workspace / "target"
        data_dir = workspace / "data"
        source = workspace / "source" / root.name
        wheel_dir.mkdir()
        source.mkdir(parents=True)
        for path in release_files(root):
            destination = source / path.relative_to(root)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, destination)
        commands = [
            [python, "-m", "pip", "wheel", str(source), "--no-deps", "--no-build-isolation", "-w", str(wheel_dir)],
        ]
        logs: list[dict[str, Any]] = []
        for command in commands:
            proc = subprocess.run(command, cwd=workspace, capture_output=True, text=True, timeout=120)
            logs.append({"command": command, "returncode": proc.returncode, "output": (proc.stdout + proc.stderr)[-6000:]})
            if proc.returncode != 0:
                return {"status": "FAIL", "phase": "wheel_build", "logs": logs}
        wheels = list(wheel_dir.glob("*.whl"))
        if len(wheels) != 1:
            return {"status": "FAIL", "phase": "wheel_discovery", "wheel_count": len(wheels), "logs": logs}
        wheel = wheels[0]
        install = [python, "-m", "pip", "install", "--no-deps", "--target", str(target), str(wheel)]
        proc = subprocess.run(install, cwd=workspace, capture_output=True, text=True, timeout=120)
        logs.append({"command": install, "returncode": proc.returncode, "output": (proc.stdout + proc.stderr)[-6000:]})
        if proc.returncode != 0:
            return {"status": "FAIL", "phase": "wheel_install", "logs": logs}
        env = dict(os.environ)
        env["PYTHONPATH"] = str(target) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        env["LIFEOS_DATA_DIR"] = str(data_dir)
        env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        smoke_commands = [
            [python, "-m", "runtime.cli", "status"],
            [python, "-m", "runtime.cli", "validate"],
            [python, "-m", "runtime.cli", "journal", "add", "wheel smoke", "--privacy", "temporary"],
            [python, "-m", "runtime.cli", "evaluate", "--case", "temporary_journal"],
        ]
        parsed: list[dict[str, Any]] = []
        for command in smoke_commands:
            proc = subprocess.run(command, cwd=workspace, env=env, capture_output=True, text=True, timeout=90)
            logs.append({"command": command, "returncode": proc.returncode, "output": (proc.stdout + proc.stderr)[-6000:]})
            if proc.returncode != 0:
                return {"status": "FAIL", "phase": "installed_smoke", "logs": logs}
            try:
                parsed.append(json.loads(proc.stdout))
            except json.JSONDecodeError:
                return {"status": "FAIL", "phase": "installed_output", "logs": logs}
        status, validation, journal, adversarial = parsed
        checks = {
            "sqlite_integrity": status.get("integrity") == "ok",
            "agent_count": status.get("agents") == expected["agents"],
            "skill_count": status.get("skills") == expected["skills"],
            "schema_count": status.get("schemas") == expected["schemas"],
            "installed_validation": validation.get("passed") is True,
            "temporary_non_persistence": journal.get("persisted") is False,
            "installed_adversarial": adversarial.get("status") == "PASS",
        }
        return {
            "status": "PASS" if all(checks.values()) else "FAIL",
            "phase": "complete",
            "checks": checks,
            "wheel_name": wheel.name,
            "wheel_sha256": sha256_file(wheel),
            "wheel_size_bytes": wheel.stat().st_size,
            "logs": logs if not all(checks.values()) else [],
        }


def run_preflight(
    root: str | Path,
    *,
    run_tests: bool = True,
    run_packaging: bool = True,
) -> PreflightResult:
    """Run all release gates without recursively testing the gate itself.

    Release-tooling tests are excluded from the preflight pytest phase because
    they unit-test this function and the isolated-wheel gate. The parametrized
    adversarial test module is also excluded because the same catalog is run as
    a separate first-class adversarial gate; immediately running all local HTTP
    cases twice can exhaust constrained loopback test environments. The complete
    deterministic suite, including both exclusions, remains a separate CI gate.

    Gates run sequentially.  This is intentionally slower than concurrent
    execution but avoids recursive package builds, nested pytest contention,
    and orphaned subprocesses in constrained local/CI environments.
    """
    root = Path(root).resolve()

    def repository_gate() -> dict[str, Any]:
        try:
            return validate_repository(root).as_dict()
        except Exception as exc:
            return {
                "root": str(root),
                "passed": False,
                "checks": [{
                    "name": "repository_validation_exception",
                    "status": "FAIL",
                    "detail": f"{type(exc).__name__}: {exc}",
                }],
            }

    def adversarial_gate() -> dict[str, Any]:
        """Run loopback-heavy adversarial cases in an isolated process.

        Control Center cases repeatedly create local HTTP servers. Keeping that
        lifecycle inside the preflight process made later pytest subprocesses
        intermittently stall in constrained runtimes even after all server
        threads had exited. Process isolation gives the gate a clean resource
        boundary while preserving the exact evaluator and JSON receipt.
        """
        env = dict(os.environ)
        env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        command = [
            os.environ.get("PYTHON", sys.executable), "-m", "runtime.cli",
            "--root", str(root), "evaluate",
        ]
        try:
            proc = subprocess.run(
                command, cwd=root, env=env, capture_output=True, text=True,
                timeout=180,
            )
            if proc.returncode != 0:
                return {
                    "status": "FAIL", "passed": 0, "failed": 1, "total": 1,
                    "error": (proc.stdout + "\n" + proc.stderr)[-6000:],
                }
            payload = json.loads(proc.stdout)
            if not isinstance(payload, dict):
                raise ValueError("adversarial evaluator returned a non-object")
            return payload
        except Exception as exc:
            return {
                "status": "FAIL", "passed": 0, "failed": 1, "total": 1,
                "error": f"{type(exc).__name__}: {exc}",
            }

    def secret_gate() -> dict[str, Any]:
        try:
            return scan_secrets(root)
        except Exception as exc:
            return {
                "status": "FAIL",
                "findings": [{
                    "file": "<scan>", "line": 0,
                    "pattern": f"{type(exc).__name__}: {exc}",
                }],
            }

    # Keep loopback-heavy adversarial evaluation last.  Even correctly closed
    # local HTTP sockets can remain in kernel TIME_WAIT state for a while; a
    # release runner should not make the ordinary deterministic test phase
    # depend on those transient system resources.
    repository = repository_gate()
    secrets = secret_gate()

    def test_shards() -> list[list[Path]]:
        """Return one clean pytest process for the bounded source-test gate.

        The loopback-heavy adversarial catalog runs later in its own process.
        Keeping the remaining deterministic modules together avoids repeated
        interpreter/startup and cryptographic-initialization overhead while
        preserving a clean process boundary from both adversarial evaluation
        and package installation.
        """
        files = [
            path for path in sorted((root / "tests").glob("test_*.py"))
            if path.name not in {
                "test_release_preflight.py", "test_release_tooling.py",
                "test_adversarial_cases.py",
            }
        ]
        return [files] if files else []

    def run_test_shard(index: int, paths: list[Path]) -> tuple[int, str]:
        env = dict(os.environ)
        env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        with tempfile.TemporaryDirectory(prefix=f"lifeos-pytest-{index}-") as td:
            workspace = Path(td)
            log_path = workspace / "pytest.log"
            command = [
                os.environ.get("PYTHON", sys.executable), "-m", "pytest", "-q",
                "-p", "no:cacheprovider", "--basetemp", str(workspace / "tmp"),
                *[str(path.relative_to(root)) for path in paths],
            ]
            # Write to a regular file rather than a captured pipe. A test that
            # briefly spawns a helper process can otherwise leave the pipe open
            # after pytest exits, causing subprocess.communicate() to wait for
            # EOF even though the actual test process completed.
            try:
                with log_path.open("w", encoding="utf-8") as log_handle:
                    proc = subprocess.run(
                        command, cwd=root, env=env, stdout=log_handle,
                        stderr=subprocess.STDOUT, text=True, timeout=180,
                    )
                output = log_path.read_text(encoding="utf-8", errors="replace")
                return proc.returncode, output.strip()
            except subprocess.TimeoutExpired:
                output = (
                    log_path.read_text(encoding="utf-8", errors="replace")
                    if log_path.exists() else ""
                )
                return 124, (output + "\npytest shard timed out").strip()

    def packaging_gate() -> dict[str, Any]:
        if not run_packaging:
            return {"status": "SKIPPED"}
        try:
            return check_wheel_install(root)
        except Exception as exc:
            return {
                "status": "FAIL", "phase": "exception",
                "error": f"{type(exc).__name__}: {exc}",
            }

    shards = test_shards() if run_tests else []
    test_results = [
        run_test_shard(index, paths)
        for index, paths in enumerate(shards, start=1)
    ]
    packaging = packaging_gate()
    adversarial = adversarial_gate()

    if run_tests:
        test_status = "PASS" if all(code == 0 for code, _ in test_results) else "FAIL"
        test_output = "\n\n".join(
            f"[shard {index}]\n{output}"
            for index, (_code, output) in enumerate(test_results, start=1)
        )[-12000:]
    else:
        test_status = "SKIPPED"
        test_output = ""

    passed = (
        repository["passed"]
        and test_status in {"PASS", "SKIPPED"}
        and adversarial["status"] == "PASS"
        and packaging["status"] in {"PASS", "SKIPPED"}
        and secrets["status"] == "PASS"
    )
    return PreflightResult(
        status="PASS" if passed else "FAIL",
        repository_validation=repository,
        test_status=test_status,
        test_output=test_output,
        adversarial_status=adversarial["status"],
        adversarial_summary={
            "passed": adversarial["passed"],
            "failed": adversarial["failed"],
            "total": adversarial["total"],
        },
        packaging_status=packaging["status"],
        packaging_summary={k: v for k, v in packaging.items() if k != "logs"},
        secret_scan=secrets,
        created_at=utc_now(),
    )


def write_readiness(root: str | Path, preflight: PreflightResult) -> Path:
    root = Path(root).resolve()
    p = root / "RELEASE_READINESS.json"
    payload = preflight.as_dict()
    payload["manifest"] = write_manifest(root)
    payload["manifest_verification"] = verify_manifest(root)
    payload["final_archive_created"] = False
    p.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def _safe_archive_member(name: str) -> Path:
    """Validate a POSIX archive member and return its relative path.

    Recovery archives are package-source artifacts, so only regular files and
    directories below one relative top-level root are accepted.
    """
    if not name or "\x00" in name:
        raise ReleaseError("unsafe archive path")
    normalized = name.replace("\\", "/")
    path = Path(normalized)
    if path.is_absolute() or normalized.startswith("/") or ".." in path.parts:
        raise ReleaseError("unsafe archive path")
    if any(part in {"", "."} for part in path.parts):
        raise ReleaseError("unsafe archive path")
    return path


def verify_recovery_archive(archive: str | Path) -> dict[str, Any]:
    """Independently verify and temporarily extract a recovery archive.

    Verification rejects traversal, absolute paths, links, devices, duplicate
    member names, multiple roots, and any extracted tree whose embedded source
    manifest does not exactly match the package-safe files.
    """
    archive = Path(archive).resolve()
    if not archive.is_file():
        raise ReleaseError("recovery archive not found")
    seen: set[str] = set()
    roots: set[str] = set()
    with tarfile.open(archive, "r:*") as handle:
        members = handle.getmembers()
        if not members:
            raise ReleaseError("empty recovery archive")
        for member in members:
            rel = _safe_archive_member(member.name)
            normalized = rel.as_posix().rstrip("/")
            if normalized in seen:
                raise ReleaseError("duplicate archive member")
            seen.add(normalized)
            roots.add(rel.parts[0])
            if member.issym():
                raise ReleaseError("unsafe symbolic link in archive")
            if member.islnk():
                raise ReleaseError("unsafe hard link in archive")
            if not (member.isfile() or member.isdir()):
                raise ReleaseError("unsafe special archive member")
        if len(roots) != 1:
            raise ReleaseError("recovery archive must contain one safe root")
        root_name = next(iter(roots))
        with tempfile.TemporaryDirectory(prefix="lifeos-recovery-verify-") as td:
            destination = Path(td).resolve()
            # Extract member-by-member after validation. Python's data filter is
            # an additional defense on supported runtimes, not the only check.
            try:
                handle.extractall(destination, members=members, filter="data")
            except TypeError:  # pragma: no cover - compatibility fallback
                handle.extractall(destination, members=members)
            extracted_root = (destination / root_name).resolve()
            if extracted_root.parent != destination or not extracted_root.is_dir():
                raise ReleaseError("unsafe extracted archive root")
            manifest = extracted_root / "MANIFEST.sha256"
            embedded = verify_manifest(extracted_root, manifest)
            if not embedded["valid"]:
                raise ReleaseError(f"embedded manifest invalid: {embedded}")
    return {
        "status": "PASS",
        "verification": "PASS",
        "path": str(archive),
        "sha256": sha256_file(archive),
        "size_bytes": archive.stat().st_size,
        "members": len(seen),
        "roots": sorted(roots),
        "embedded_manifest": embedded,
    }


def create_recovery_archive(root: str | Path, output: str | Path) -> dict[str, Any]:
    root = Path(root).resolve()
    output = Path(output).resolve()
    try:
        output.relative_to(root)
    except ValueError:
        pass
    else:
        raise ReleaseError("recovery archive must be outside the source tree")
    output.parent.mkdir(parents=True, exist_ok=True)
    write_manifest(root)
    verification = verify_manifest(root)
    if not verification["valid"]:
        raise ReleaseError(f"manifest invalid: {verification}")
    mode = "w:gz" if output.name.endswith(".tar.gz") else "w"
    package_files = release_files(root)
    supplemental = [root / "RELEASE_READINESS.json"] if (root / "RELEASE_READINESS.json").is_file() else []
    with tarfile.open(output, mode, format=tarfile.PAX_FORMAT) as tar:
        for path in [*package_files, *supplemental]:
            tar.add(
                path,
                arcname=(Path(root.name) / path.relative_to(root)).as_posix(),
                recursive=False,
            )
        tar.add(
            root / "MANIFEST.sha256",
            arcname=(Path(root.name) / "MANIFEST.sha256").as_posix(),
            recursive=False,
        )
    verified = verify_recovery_archive(output)
    return {
        **verified,
        "files": len(package_files) + len(supplemental) + 1,
        "kind": "temporary_recovery_archive",
        "final_zip": False,
    }


def create_final_zip(
    root: str | Path,
    output: str | Path,
    *,
    authorize_final: bool = False,
) -> dict[str, Any]:
    root = Path(root).resolve()
    if not authorize_final:
        raise ReleaseError("final ZIP creation requires explicit authorization")
    checkpoint = (root / "PROJECT_CHECKPOINT.md").read_text(encoding="utf-8")
    if "Status: COMPLETE" not in checkpoint:
        raise ReleaseError("project checkpoint is not COMPLETE")
    preflight = run_preflight(root)
    if preflight.status != "PASS":
        raise ReleaseError("release preflight failed")
    write_manifest(root)
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in release_files(root):
            zf.write(path, (Path(root.name) / path.relative_to(root)).as_posix())
        zf.write(root / "MANIFEST.sha256", (Path(root.name) / "MANIFEST.sha256").as_posix())
    return {
        "path": str(output),
        "sha256": sha256_file(output),
        "size_bytes": output.stat().st_size,
        "kind": "final_zip",
    }
