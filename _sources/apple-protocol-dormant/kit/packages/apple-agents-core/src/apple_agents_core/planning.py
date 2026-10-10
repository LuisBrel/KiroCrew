from __future__ import annotations

import re
from pathlib import Path

from .errors import AgentSystemError
from .graph import validate_acyclic
from .models import TaskGraph, TaskSpec

REQUIRED_HEADINGS = ("Problem", "User outcome", "In scope", "Out of scope", "Acceptance criteria")


def parse_feature(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    sections: dict[str, str] = {}
    matches = list(re.finditer(r"^##\s+(.+?)\s*$", text, flags=re.MULTILINE))
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        sections[match.group(1).strip()] = text[start:end].strip()
    missing = [heading for heading in REQUIRED_HEADINGS if not sections.get(heading)]
    if missing:
        raise AgentSystemError("FEATURE_INCOMPLETE", "Feature specification is missing required sections", {"missing": missing})
    return sections


def deterministic_plan(feature_name: str, run_id: str) -> TaskGraph:
    tasks = [
        TaskSpec(id="PROD-001", title="Confirm product readiness and state coverage", role="Product Manager", dependencies=[], file_scopes=["product-ux/**", "examples/reference-feature-delivery/product/**"], acceptance_criteria=["All required product fields are complete", "Risky behavior has rollout and rollback"], required_tests=["product-readiness schema validation"]),
        TaskSpec(id="SPEC-002", title="Produce testable specification and acceptance trace", role="Specification Agent", dependencies=["PROD-001"], file_scopes=["examples/reference-feature-delivery/specification/**"], acceptance_criteria=["Acceptance criteria are observable and unambiguous"], required_tests=["task graph schema validation"]),
        TaskSpec(id="ARCH-003", title="Define module boundaries and data flow", role="Principal Apple Architect", dependencies=["SPEC-002"], file_scopes=["docs/architecture/**", "docs/adr/**"], acceptance_criteria=["Architecture identifies concurrency, persistence, and rollback boundaries"], required_tests=["Mermaid syntax check", "ADR completeness check"]),
        TaskSpec(id="IOS-101", title="Implement Apple client behavior", role="iOS Engineer", dependencies=["ARCH-003"], file_scopes=["apps/golden-reference-product/**", "packages/AppleProductCore/Sources/**"], acceptance_criteria=["Client exposes loading, offline, validation, and retry states", "Accessibility identifiers cover the critical flow"], required_tests=["AppleProductCore unit tests", "XCUITest critical flow when Xcode is available"]),
        TaskSpec(id="API-202", title="Implement contract and backend behavior", role="Backend/API Engineer", dependencies=["ARCH-003"], file_scopes=["packages/reference-backend/**", "backend-platform/api/**"], acceptance_criteria=["Operation is authenticated and idempotent", "Migration has a documented rollback"], required_tests=["reference backend unit tests", "OpenAPI schema validation"]),
        TaskSpec(id="TEST-301", title="Add integration and failure-state tests", role="Build and Test Engineer", dependencies=["IOS-101", "API-202"], file_scopes=["tests/**", "quality-security-release/test-plans/**"], acceptance_criteria=["Every acceptance criterion maps to test evidence"], required_tests=["cross-platform integration tests"]),
        TaskSpec(id="INT-302", title="Integrate implementation branches", role="Integration Engineer", dependencies=["TEST-301"], file_scopes=["examples/reference-feature-delivery/handoffs/**"], acceptance_criteria=["No overlapping exclusive ownership remains", "Integration handoff records exact commits"], required_tests=["repository validation"]),
        TaskSpec(id="REV-401", title="Perform independent UI, accessibility, security, and privacy review", role="Final Verification Agent", dependencies=["INT-302"], file_scopes=["examples/reference-feature-delivery/reviews/**", "docs/reports/**"], acceptance_criteria=["Reviewer is independent", "Findings link to criteria or policy"], required_tests=["reviewer-independence test", "security validation"]),
    ]
    graph = TaskGraph(feature=feature_name, run_id=run_id, tasks=tasks, unresolved_decisions=[])
    validate_acyclic(graph)
    return graph
