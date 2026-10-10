#!/usr/bin/env python3
"""Build the self-contained Apple Engineering app snapshot.

This is a build-time importer only. The generated app never reads the source
checkout at runtime. It copies the reviewed Apple Protocol knowledge into
``library/``, generates the KiroCrew team (``tools/apple_team.py``) and records
checksums for every imported file (``tools/library_seal.py``).

Needs git (to prove the source checkout is clean and record its commit) and
PyYAML. A library edit made without git is resealed with
``tools/library_seal.py --reseal`` and must be re-imported here afterwards.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import apple_team  # noqa: E402
import library_seal  # noqa: E402
from apple_team import APP_NAME, build_manifest  # noqa: E402,F401  (build_manifest is re-exported for tests)
from library_seal import EXCLUDED_NAMES  # noqa: E402,F401  (re-exported for tests)

SOURCE_REPOSITORY = "nibelung-vault/kirocrew_apps"
SOURCE_REPOSITORY_ID = 1360666383
# Hardened like library/scripts/inspect_repo.py: a status call must not run repo hooks.
GIT_SAFE = ["-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]


def run_git(repo: Path, *args: str) -> str:
    try:
        return subprocess.run(
            ["git", *GIT_SAFE, "-C", str(repo), *args],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="strict",
            timeout=60,
        ).stdout.strip()
    except subprocess.TimeoutExpired as exc:
        raise SystemExit(f"git timed out after 60s: git {' '.join(args)}") from exc


def ignored(_directory: str, names: list[str]) -> set[str]:
    return {name for name in names if library_seal.excluded_name(name)}


def safe_replace_tree(source: Path, destination: Path, app_root: Path) -> None:
    resolved_app = app_root.resolve()
    resolved_destination = destination.resolve(strict=False)
    if resolved_destination == resolved_app or not resolved_destination.is_relative_to(resolved_app):
        raise ValueError(f"refusing destination outside app root: {destination}")
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination, ignore=ignored)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True, help="Path to the canonical apple-protocol-dormant directory (kirocrew_apps/_sources/apple-protocol-dormant)")
    args = parser.parse_args()

    source = args.source.expanduser().resolve()
    app_root = Path(__file__).resolve().parents[1]
    # Resolve the enclosing repository and the source's repo-relative path so the
    # dirty-source check keeps working wherever the dormant tree is nested.
    source_repo = Path(run_git(source.parent, "rev-parse", "--show-toplevel"))
    source_relative = source.relative_to(source_repo).as_posix()
    app_kit = source / "kit" / "app-kit"
    agent_system = source / "kit" / "agent-system"
    required = [
        source / "AGENTS.md",
        source / "LICENSE",
        app_kit / "AGENTS.md",
        agent_system / "CORE_CONTRACT.md",
        agent_system / "registries" / "personas.yaml",
        agent_system / "registries" / "teams.yaml",
        agent_system / "registries" / "app-kit-integration.json",
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise SystemExit("missing canonical source files: " + ", ".join(missing))

    source_status = run_git(source_repo, "status", "--porcelain", "--", source_relative)
    if source_status:
        raise SystemExit("apple-protocol-dormant source is dirty; review or commit it before importing")

    library = app_root / "library"
    safe_replace_tree(app_kit, library, app_root)
    library_agent_system = library / "agent-system"
    library_agent_system.mkdir(parents=True, exist_ok=True)
    for directory in library_seal.AGENT_SYSTEM_DIRS:
        safe_replace_tree(agent_system / directory, library_agent_system / directory, app_root)
    shutil.copy2(agent_system / "CORE_CONTRACT.md", library_agent_system / "CORE_CONTRACT.md")
    shutil.copy2(source / "LICENSE", library / "APPLE_PROTOCOL_LICENSE")
    library_seal.write_checksums(library)

    written = apple_team.write_all(app_root)

    imported_files, selection_digest = library_seal.capture(app_root)
    source_commit = run_git(source_repo, "rev-parse", "HEAD")
    source_path_commit = run_git(source_repo, "log", "-1", "--format=%H", "--", source_relative)
    provenance: dict[str, Any] = {
        "schema": "kirocrew.apple-engineering.source-provenance.v1",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "source": {
            "repository": SOURCE_REPOSITORY,
            "repositoryId": SOURCE_REPOSITORY_ID,
            "logicalRoot": "apple-protocol-dormant",
            "checkoutCommit": source_commit,
            "pathCommit": source_path_commit,
            "cleanAtImport": True,
            "license": "Apache-2.0",
        },
        "capture": {
            "runtimeReadsSourceCheckout": False,
            "files": imported_files,
            "selectionDigestSha256": selection_digest,
        },
        "postImportEdits": [],
        "authority": {
            "runtime": "KiroCrew Core",
            "projectAndRepository": "host-observed-or-unknown",
            "modelAndTools": "role-scoped agent configs, host approval gate",
            "approvals": "KiroCrew host only",
            "release": "founder plus independent evidence",
        },
    }
    library_seal.write_json(app_root / library_seal.PROVENANCE, provenance)

    print(
        json.dumps(
            {
                "app": APP_NAME,
                "generated": written,
                "libraryFiles": len(imported_files),
                "selectionDigestSha256": selection_digest,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
