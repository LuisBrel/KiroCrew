#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import re
import tomllib
import plistlib
from datetime import UTC, datetime
from collections import defaultdict
from pathlib import Path

import jsonschema
from apple_agents_core.schema_validation import local_validator
import yaml

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {".venv","venv",".ruff_cache","Atlas.xcodeproj",".local","FieldBrief.xcodeproj",".git", ".build", "node_modules", "dist", "__pycache__", ".pytest_cache", ".apple-agents", "runtime"}
SKILL_HEADINGS = ["## Purpose", "## Required inputs", "## Procedure", "## Validation", "## Stop conditions", "## Output", "## References"]
PERSONA_HEADINGS = [
    "## Mission", "## Scope", "## Inputs", "## Outputs", "## Required skills", "## Allowed tools",
    "## Forbidden actions", "## Approval boundaries", "## Preflight checklist", "## Working procedure",
    "## Required evidence", "## Handoff contract", "## Completion criteria", "## Escalation conditions", "## Anti-patterns",
]


def result(name: str, ok: bool, detail: object) -> dict[str, object]:
    return {"name": name, "status": "PASS" if ok else "FAIL", "detail": detail}


def frontmatter(text: str) -> tuple[dict[str, object], str]:
    if not text.startswith("---\n"):
        raise ValueError("missing YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("unterminated YAML frontmatter")
    data = yaml.safe_load(text[4:end])
    if not isinstance(data, dict):
        raise ValueError("frontmatter is not an object")
    return data, text[end + 5 :]


def section(text: str, heading: str) -> str:
    start = text.find(heading)
    if start < 0:
        return ""
    start += len(heading)
    end = text.find("\n## ", start)
    return text[start : end if end >= 0 else len(text)].strip()


def main() -> int:
    checks: list[dict[str, object]] = []

    empty: list[str] = []
    parse_errors: list[dict[str, str]] = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in SKIP_PARTS for part in path.relative_to(ROOT).parts):
            continue
        if path.stat().st_size == 0:
            empty.append(path.relative_to(ROOT).as_posix())
        try:
            if path.suffix == ".json":
                json.loads(path.read_text(encoding="utf-8"))
            elif path.name.endswith(".xcprivacy"):
                plistlib.loads(path.read_bytes())
            elif path.suffix in {".yaml", ".yml"}:
                yaml.safe_load(path.read_text(encoding="utf-8"))
            elif path.suffix == ".toml":
                tomllib.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            parse_errors.append({"path": path.relative_to(ROOT).as_posix(), "error": str(exc)[:200]})
    checks.append(result("empty files", not empty, empty))
    checks.append(result("JSON YAML TOML parsing", not parse_errors, parse_errors[:20]))

    skill_errors: list[str] = []
    body_hashes: dict[str, list[str]] = defaultdict(list)
    purpose_hashes: dict[str, list[str]] = defaultdict(list)
    skill_paths = sorted((ROOT / "agent-system/skills").glob("*/SKILL.md"))
    for path in skill_paths:
        relative = path.relative_to(ROOT).as_posix()
        try:
            metadata, body = frontmatter(path.read_text(encoding="utf-8"))
            if metadata.get("name") != path.parent.name:
                skill_errors.append(f"{relative}: frontmatter name does not match directory")
            if not isinstance(metadata.get("description"), str) or len(str(metadata.get("description"))) < 20:
                skill_errors.append(f"{relative}: trigger description is missing or too short")
            for heading in SKILL_HEADINGS:
                if heading not in body:
                    skill_errors.append(f"{relative}: missing {heading}")
            if "Last verified:" not in body or "Responsible persona:" not in body or "Required recheck interval:" not in body:
                skill_errors.append(f"{relative}: missing source-staleness metadata")
            checklist = path.parent / "references/checklist.md"
            if not checklist.is_file():
                skill_errors.append(f"{relative}: missing references/checklist.md")
            normalized = re.sub(r"\s+", " ", body).strip().casefold()
            body_hashes[hashlib.sha256(normalized.encode()).hexdigest()].append(relative)
            purpose = re.sub(r"\s+", " ", section(body, "## Purpose")).strip().casefold()
            purpose_hashes[hashlib.sha256(purpose.encode()).hexdigest()].append(relative)
        except Exception as exc:
            skill_errors.append(f"{relative}: {exc}")
    duplicate_bodies = [paths for paths in body_hashes.values() if len(paths) > 1]
    duplicate_purposes = [paths for paths in purpose_hashes.values() if len(paths) > 1]
    checks.append(result("skill packaging and frontmatter", not skill_errors, skill_errors[:30]))
    checks.append(result("distinct skill bodies", not duplicate_bodies and not duplicate_purposes, {"body_duplicates": duplicate_bodies[:5], "purpose_duplicates": duplicate_purposes[:5]}))

    persona_errors: list[str] = []
    missions: dict[str, list[str]] = defaultdict(list)
    persona_paths = sorted((ROOT / "agent-system/personas").glob("*.md"))
    for path in persona_paths:
        text = path.read_text(encoding="utf-8")
        for heading in PERSONA_HEADINGS:
            if heading not in text:
                persona_errors.append(f"{path.name}: missing {heading}")
        mission = re.sub(r"\s+", " ", section(text, "## Mission")).strip().casefold()
        missions[hashlib.sha256(mission.encode()).hexdigest()].append(path.name)
    duplicate_missions = [paths for paths in missions.values() if len(paths) > 1]
    checks.append(result("persona completeness and distinct missions", not persona_errors and not duplicate_missions, {"errors": persona_errors[:20], "duplicate_missions": duplicate_missions[:5]}))

    registry_errors: list[str] = []
    skill_registry_path = ROOT / "agent-system/registries/skills-index.yaml"
    skill_registry = yaml.safe_load(skill_registry_path.read_text(encoding="utf-8"))
    skill_schema = json.loads((ROOT / "schemas/skill-registry.schema.json").read_text(encoding="utf-8"))
    for error in jsonschema.Draft202012Validator(skill_schema).iter_errors(skill_registry):
        registry_errors.append(f"skills-index: {list(error.path)} {error.message}")
    persona_registry = yaml.safe_load((ROOT / "agent-system/registries/personas.yaml").read_text(encoding="utf-8"))
    persona_schema = json.loads((ROOT / "schemas/agent-persona-registry.schema.json").read_text(encoding="utf-8"))
    for error in jsonschema.Draft202012Validator(persona_schema).iter_errors(persona_registry):
        registry_errors.append(f"personas: {list(error.path)} {error.message}")
    persona_names = {path.stem for path in persona_paths}
    eval_ids = {
        json.loads(path.read_text(encoding="utf-8"))["id"]
        for path in (ROOT / "packages/agent-eval-lab/evals/cases").glob("*/*/case.json")
    }
    for entry in skill_registry.get("skills", []):
        if not (ROOT / entry["path"]).is_file():
            registry_errors.append(f"{entry['name']}: missing skill path")
        if entry["owner"] not in persona_names:
            registry_errors.append(f"{entry['name']}: unknown owner {entry['owner']}")
        unknown = sorted(set(entry["evaluation_cases"]) - eval_ids)
        if unknown:
            registry_errors.append(f"{entry['name']}: unknown evaluation cases {unknown}")
    checks.append(result("registries and references", not registry_errors, registry_errors[:30]))

    eval_errors: list[str] = []
    eval_schema = json.loads((ROOT / "schemas/evaluation-case.schema.json").read_text(encoding="utf-8"))
    seen_eval_ids: set[str] = set()
    case_paths = sorted((ROOT / "packages/agent-eval-lab/evals/cases").glob("*/*/case.json"))
    for path in case_paths:
        case = json.loads(path.read_text(encoding="utf-8"))
        for error in jsonschema.Draft202012Validator(eval_schema).iter_errors(case):
            eval_errors.append(f"{path.relative_to(ROOT)}: {list(error.path)} {error.message}")
        if case.get("id") in seen_eval_ids:
            eval_errors.append(f"duplicate evaluation id: {case.get('id')}")
        seen_eval_ids.add(case.get("id"))
        fixture = path.parent / str(case.get("fixture", ""))
        if not fixture.is_file():
            eval_errors.append(f"{path.relative_to(ROOT)}: missing fixture {case.get('fixture')}")
    checks.append(result("evaluation cases and fixtures", not eval_errors, eval_errors[:30]))

    structured_example_errors: list[str] = []
    structured_examples = [
        ("examples/reference-feature-delivery/task-graph.yaml", "schemas/task-graph.schema.json"),
        ("examples/reference-feature-delivery/file-ownership.yaml", "schemas/file-ownership.schema.json"),
        ("examples/reference-feature-delivery/checkpoint.json", "schemas/checkpoint-metadata.schema.json"),
        ("packages/secure-mcp-gateway/policies/example.yaml", "schemas/mcp-policy.schema.json"),
        ("quality-security-release/device-matrix/default.yaml", "schemas/device-matrix.schema.json"),
        ("examples/sample-generated-projects/Aurora/product-ux/PRODUCT_READINESS.yaml", "schemas/product-readiness.schema.json"),
        ("examples/sample-generated-projects/Compass/product-ux/PRODUCT_READINESS.yaml", "schemas/product-readiness.schema.json"),
    ]
    for data_relative, schema_relative in structured_examples:
        data_path = ROOT / data_relative
        schema_path = ROOT / schema_relative
        instance = json.loads(data_path.read_text(encoding="utf-8")) if data_path.suffix == ".json" else yaml.safe_load(data_path.read_text(encoding="utf-8"))
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        validator = local_validator(schema_path, ROOT, check_formats=True)
        for error in validator.iter_errors(instance):
            structured_example_errors.append(f"{data_relative}: {list(error.path)} {error.message}")
    checks.append(result("operational examples against schemas", not structured_example_errors, structured_example_errors[:30]))

    source_metadata_errors: list[str] = []
    for path in (ROOT / "apple-engineering").rglob("*.md"):
        if path.name == "AGENTS.md":
            continue
        text = path.read_text(encoding="utf-8")
        if "Last verified:" not in text or "## References" not in text:
            source_metadata_errors.append(path.relative_to(ROOT).as_posix())
    checks.append(result("source-dependent guidance metadata", not source_metadata_errors, source_metadata_errors[:30]))

    critical_tests = {
        "control plane": ROOT / "tests/test_engine_demo.py",
        "state and graph": ROOT / "tests/test_state_graph_progress.py",
        "database and checkpoints": ROOT / "tests/test_database_checkpoint.py",
        "path and ownership": ROOT / "tests/test_paths_ownership_git.py",
        "generator": ROOT / "tests/test_generator.py",
        "knowledge and device labs": ROOT / "tests/test_knowledge_device.py",
        "schemas and API": ROOT / "tests/test_schemas_api.py",
        "dashboard": ROOT / "apps/observability-dashboard/tests/state.test.mjs",
        "MCP gateway": ROOT / "packages/secure-mcp-gateway/tests/security.test.mjs",
        "AppleProductCore": ROOT / "packages/AppleProductCore/Tests/AppleProductCoreTests/CoreTests.swift",
        "AppleProductUI": ROOT / "packages/AppleProductUI/Tests/AppleProductUITests.swift",
        "reference backend": ROOT / "packages/reference-backend/Tests/ReferenceBackendCoreTests/BackendTests.swift",
    }
    missing_tests = [name for name, path in critical_tests.items() if not path.is_file()]
    checks.append(result("critical module test presence", not missing_tests, missing_tests))

    overall = "PASS" if all(check["status"] == "PASS" for check in checks) else "FAIL"
    report = {"status": overall, "generated_at": datetime.now(UTC).isoformat(), "checks": checks}
    report_dir = ROOT / "docs/reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "CONTENT_QUALITY_REPORT.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = ["# Content Quality Report", "", f"Overall: **{overall}**", "", "| Check | Status | Detail |", "|---|---|---|"]
    for check in checks:
        detail = json.dumps(check["detail"], ensure_ascii=False).replace("|", "/")
        lines.append(f"| {check['name']} | {check['status']} | {detail[:300]} |")
    lines += ["", "The skill and guidance collections use a consistent operational scaffold, but their purpose statements, central rules, owners, triggers, and evaluation links are checked for distinctness."]
    (report_dir / "CONTENT_QUALITY_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
